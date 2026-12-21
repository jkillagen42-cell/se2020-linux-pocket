// SPDX-License-Identifier: MIT
/*
 * PC-only xHCI short-Setup research trigger for the iPhone SE 2020 (D79/A13).
 *
 * This module takes one xHCI controller away from xhci_hcd, resets one USB2 port,
 * addresses the DFU device and submits Setup Stage TRBs whose transfer length is
 * shorter than the normal eight bytes. The T8030 sequence is supplied by
 * t8030_exploit.c. It writes no flash.
 */
#include <linux/compiler.h>
#include <linux/delay.h>
#include <linux/device.h>
#include <linux/dma-mapping.h>
#include <linux/errno.h>
#include <linux/io.h>
#include <linux/jiffies.h>
#include <linux/kernel.h>
#include <linux/module.h>
#include <linux/pci.h>
#include <linux/slab.h>
#include <linux/string.h>
#include <linux/types.h>
#include <linux/usb.h>

#include "xhci_short.h"

#ifndef PCI_CLASS_SERIAL_USB_XHCI
#define PCI_CLASS_SERIAL_USB_XHCI 0x0c0330
#endif

#define XHCI_CMD_TRBS 256
#define XHCI_EVT_TRBS 256
#define XHCI_XFER_TRBS 65536
#define XHCI_SETUP_LEN 8
#define XHCI_EP0_MAXPACKET 64
#define XHCI_CSZ_32 0

#define XHCI_CAPLENGTH 0x00
#define XHCI_HCIVERSION 0x02
#define XHCI_HCSPARAMS1 0x04
#define XHCI_HCCPARAMS1 0x10
#define XHCI_DBOFF 0x14
#define XHCI_RTSOFF 0x18

#define XHCI_USBCMD 0x00
#define XHCI_USBSTS 0x04
#define XHCI_CRCR 0x18
#define XHCI_DCBAAP 0x30
#define XHCI_CONFIG 0x38
#define XHCI_PORTS 0x400
#define XHCI_RT_IR0 0x20
#define XHCI_IMAN 0x00
#define XHCI_ERSTSZ 0x08
#define XHCI_ERSTBA 0x10
#define XHCI_ERDP 0x18

#define XHCI_CMD_RUN BIT(0)
#define XHCI_STS_HALT BIT(0)
#define XHCI_STS_CNR BIT(11)
#define XHCI_HCC_CSZ BIT(2)

#define PORTSC_CCS BIT(0)
#define PORTSC_PED BIT(1)
#define PORTSC_PR BIT(4)
#define PORTSC_PP BIT(9)
#define PORTSC_SPEED_SHIFT 10
#define PORTSC_SPEED_MASK 0xf
#define PORTSC_CSC BIT(17)
#define PORTSC_PEC BIT(18)
#define PORTSC_WRC BIT(19)
#define PORTSC_PRC BIT(21)
#define PORTSC_PLC BIT(22)
#define PORTSC_OCC BIT(23)

#define TRB_CYCLE BIT(0)
#define TRB_IOC BIT(5)
#define TRB_IDT BIT(6)
#define TRB_TYPE_SHIFT 10
#define TRB_TYPE_MASK 0x3f
#define TRB_SLOT_SHIFT 24
#define TRB_LEN_MASK 0x1ffff
#define TRB_DIR_IN BIT(16)
#define TRB_TX_TYPE_SHIFT 16
#define TRB_DATA_OUT 2
#define TRB_DATA_IN 3
#define TRB_BSR BIT(9)

#define TRB_TYPE(p) ((p) << TRB_TYPE_SHIFT)
#define TRB_SLOT(p) ((p) << TRB_SLOT_SHIFT)
#define TRB_LEN(p) ((p) & TRB_LEN_MASK)
#define TRB_TX_TYPE(p) ((p) << TRB_TX_TYPE_SHIFT)

#define TRB_TYPE_SETUP 2
#define TRB_TYPE_DATA 3
#define TRB_TYPE_STATUS 4
#define TRB_TYPE_ENABLE_SLOT 9
#define TRB_TYPE_ADDRESS_DEVICE 11
#define TRB_TYPE_RESET_DEVICE 17
#define TRB_TYPE_TRANSFER_EVENT 32
#define TRB_TYPE_COMMAND_EVENT 33
#define TRB_TYPE_PORT_STATUS_EVENT 34

#define COMP_SUCCESS 1
#define COMP_SHORT_PACKET 13
#define COMP_STOPPED 26
#define COMP_STOPPED_SHORT_PACKET 28

#define SLOT_FLAG BIT(0)
#define EP0_FLAG BIT(1)
#define ERR_COUNT(n) ((n) << 1)
#define EP_TYPE(p) ((p) << 3)
#define CTRL_EP 4
#define MAX_PACKET(p) ((p) << 16)
#define LAST_CTX(p) ((p) << 27)
#define ROOT_HUB_PORT(p) ((p) << 16)
#define DEV_SPEED(p) ((p) << 20)

struct xhci_trb {
    u32 field[4];
};

struct xhci_erst_entry {
    u64 seg_addr;
    u32 seg_size;
    u32 rsvd;
};

struct xhci_short_host {
    struct pci_dev *pdev;
    void __iomem *base;
    void __iomem *op;
    void __iomem *rt;
    void __iomem *db;

    u64 dcbaa_dma;
    u64 cmd_dma;
    u64 evt_dma;
    u64 erst_dma;
    u64 xfer_dma;
    u64 input_dma;
    u64 dev_ctx_dma;

    u64 *dcbaa;
    struct xhci_trb *cmd_ring;
    struct xhci_trb *evt_ring;
    struct xhci_erst_entry *erst;
    struct xhci_trb *xfer_ring;
    u32 *input_ctx;
    u32 *dev_ctx;

    u32 cmd_enq;
    u32 cmd_cycle;
    u32 evt_deq;
    u32 evt_cycle;
    u32 xfer_enq;

    u32 max_slots;
    u32 max_ports;
    u32 ctx_size;
    u32 slot_id;
    u32 port;
    u32 speed;
    u32 portsc;

    int mode;
    int timeout_ms;
    bool region_requested;
};

static struct xhci_short_host *g_host;
static int mode = 0;
static int port = 0;
static int timeout_ms = 15000;
static int result = 0;
static char *bdf = "";
static char detail[160] = "not run";

module_param(mode, int, 0444);
MODULE_PARM_DESC(mode, "0=short Setup only, 1=short Setup + status, 2=address only");
module_param(port, int, 0444);
MODULE_PARM_DESC(port, "1-based xHCI root port; 0 scans for a connected port");
module_param(timeout_ms, int, 0444);
MODULE_PARM_DESC(timeout_ms, "timeout for one xHCI event in milliseconds");
module_param(bdf, charp, 0444);
MODULE_PARM_DESC(bdf, "xHCI PCI address domain:bus:slot.function; empty selects the controller with the Apple DFU device");
module_param(result, int, 0444);
MODULE_PARM_DESC(result, "1=sequence sent (verify PWND separately), 2=reserved, 3=address only, negative=error");
module_param_string(detail, detail, sizeof(detail), 0444);
MODULE_PARM_DESC(detail, "short diagnostic of the last run");

static void __printf(1, 2) host_set_detail(const char *fmt, ...)
{
    va_list args;

    va_start(args, fmt);
    vscnprintf(detail, sizeof(detail), fmt, args);
    va_end(args);
}

static inline u32 host_read(u32 off)
{
    return readl(g_host->op + off);
}

static inline void host_write(u32 val, u32 off)
{
    writel(val, g_host->op + off);
}

static inline u64 host_read64(u32 off)
{
    return (u64)readl(g_host->op + off) |
           ((u64)readl(g_host->op + off + 4) << 32);
}

static inline void host_write64(u64 val, u32 off)
{
    /* xHCI 64-bit registers must be written high dword first. */
    writel((u32)(val >> 32), g_host->op + off + 4);
    writel((u32)val, g_host->op + off);
}

static void host_evt_update(void)
{
    u64 ptr = g_host->evt_dma + (u64)g_host->evt_deq * sizeof(struct xhci_trb);

    writel((u32)(ptr >> 32), g_host->rt + XHCI_RT_IR0 + XHCI_ERDP + 4);
    writel((u32)ptr | BIT(3), g_host->rt + XHCI_RT_IR0 + XHCI_ERDP);
}

static void host_evt_advance(void)
{
    g_host->evt_deq++;
    if (g_host->evt_deq >= XHCI_EVT_TRBS) {
        g_host->evt_deq = 0;
        g_host->evt_cycle ^= 1;
    }
    host_evt_update();
}

static int host_wait_event(u32 *type, u32 *comp_code, u32 *slot_id)
{
    unsigned long end = jiffies + msecs_to_jiffies(g_host->timeout_ms);

    while (time_before(jiffies, end)) {
        struct xhci_trb *ev = &g_host->evt_ring[g_host->evt_deq];
        u32 flags = READ_ONCE(ev->field[3]);
        u32 status;
        u32 t;
        u32 code;
        u32 sid;

        if ((flags & TRB_CYCLE) != g_host->evt_cycle) {
            udelay(10);
            continue;
        }

        rmb();
        status = READ_ONCE(ev->field[2]);
        t = (flags >> TRB_TYPE_SHIFT) & TRB_TYPE_MASK;
        code = (status >> 24) & 0xff;
        sid = (flags >> TRB_SLOT_SHIFT) & 0xff;

        host_evt_advance();

        if (type)
            *type = t;
        if (comp_code)
            *comp_code = code;
        if (slot_id)
            *slot_id = sid;
        return 0;
    }

    return -ETIMEDOUT;
}

static int host_wait_transfer(void)
{
    unsigned long end = jiffies + msecs_to_jiffies(g_host->timeout_ms);

    while (time_before(jiffies, end)) {
        u32 type;
        u32 code;
        int ret = host_wait_event(&type, &code, NULL);

        if (ret)
            return ret;
        if (type == TRB_TYPE_TRANSFER_EVENT) {
            if (code == COMP_SUCCESS || code == COMP_SHORT_PACKET ||
                code == COMP_STOPPED || code == COMP_STOPPED_SHORT_PACKET)
                return 0;
            return -EIO;
        }
        /* A port-status or other event does not complete this transfer. */
    }

    return -ETIMEDOUT;
}

static int host_wait_command(u32 *slot_id)
{
    unsigned long end = jiffies + msecs_to_jiffies(g_host->timeout_ms);

    while (time_before(jiffies, end)) {
        u32 type;
        u32 code;
        u32 sid;
        int ret = host_wait_event(&type, &code, &sid);

        if (ret)
            return ret;
        if (type == TRB_TYPE_COMMAND_EVENT) {
            if (slot_id)
                *slot_id = sid;
            return code == COMP_SUCCESS ? 0 : -EIO;
        }
        if (type == TRB_TYPE_PORT_STATUS_EVENT)
            continue;
        /* Ignore an unrelated event and keep waiting for this command. */
    }

    return -ETIMEDOUT;
}

static int host_ring_command(void)
{
    wmb();
    writel(0, g_host->db);
    return 0;
}

static int host_cmd_submit(struct xhci_trb *trb, u32 *slot_id)
{
    struct xhci_trb *cmd;

    if (g_host->cmd_enq >= XHCI_CMD_TRBS) {
        host_set_detail("command ring full");
        return -EIO;
    }

    cmd = &g_host->cmd_ring[g_host->cmd_enq++];
    *cmd = *trb;
    cmd->field[3] |= g_host->cmd_cycle;
    wmb();
    host_ring_command();
    return host_wait_command(slot_id);
}

static int host_xfer_add(u32 d0, u32 d1, u32 d2, u32 d3)
{
    struct xhci_trb *trb;

    if (g_host->xfer_enq >= XHCI_XFER_TRBS) {
        host_set_detail("transfer ring full");
        return -EIO;
    }

    trb = &g_host->xfer_ring[g_host->xfer_enq++];
    trb->field[0] = d0;
    trb->field[1] = d1;
    trb->field[2] = d2;
    trb->field[3] = d3 | TRB_CYCLE;
    return 0;
}

static void host_ring_slot(void)
{
    wmb();
    writel(1, g_host->db + 4 * g_host->slot_id);
}

static int host_setup_short_impl(struct xhci_short_host *h, const void *setup,
                                 size_t len, bool with_status)
{
    u32 setup_dw[2] = { 0, 0 };
    u32 flags = TRB_TYPE(TRB_TYPE_SETUP) | TRB_IDT;
    size_t needed = with_status ? 2 : 1;
    int ret;

    if (!h || !setup || (len != 4 && len != 8))
        return -EINVAL;

    /* Reserve an 8-byte setup packet: never leave a partial transfer on the ring. */
    if (g_host->xfer_enq + needed > XHCI_XFER_TRBS) {
        host_set_detail("transfer ring full before setup");
        return -EOVERFLOW;
    }

    memcpy(setup_dw, setup, len);

    if (!with_status)
        flags |= TRB_IOC;

    ret = host_xfer_add(setup_dw[0], setup_dw[1],
                        TRB_LEN(len) | TRB_TX_TYPE(0), flags);
    if (ret)
        return ret;

    if (with_status) {
        ret = host_xfer_add(0, 0, 0,
                            TRB_TYPE(TRB_TYPE_STATUS) | TRB_DIR_IN | TRB_IOC);
        if (ret)
            return ret;
    }

    host_ring_slot();
    return host_wait_transfer();
}

static int host_setup_short(struct se2020_usb *usb, const void *setup, size_t len)
{
    struct xhci_short_host *h = (struct xhci_short_host *)usb;

    /* mode 0 is the raw PIO-like short Setup; mode 1 adds a status stage. */
    return host_setup_short_impl(h, setup, len, h->mode == 1);
}

static int host_setup8(struct se2020_usb *usb, const void *setup)
{
    struct xhci_short_host *h = (struct xhci_short_host *)usb;

    return host_setup_short_impl(h, setup, XHCI_SETUP_LEN, true);
}

static int host_out_data1(struct se2020_usb *usb, const void *data, size_t len)
{
    u32 payload[2] = { 0, 0 };
    int ret;

    (void)usb;
    if (!data || !len || len > sizeof(payload))
        return -EINVAL;

    memcpy(payload, data, len);

    /* Best effort for usbliter8's raw OUT/DATA1: a lone Data Stage TRB with
     * immediate data and no Setup Stage before it. xHCI may reject a data
     * stage that is not part of a control transfer. */
    ret = host_xfer_add(payload[0], payload[1], TRB_LEN(len),
                        TRB_TYPE(TRB_TYPE_DATA) | TRB_IDT | TRB_IOC);
    if (ret)
        return ret;

    host_ring_slot();
    return host_wait_transfer();
}

static int host_control(struct se2020_usb *usb, const void *setup, void *data,
                        size_t len, bool data_in)
{
    u32 setup_dw[2] = { 0, 0 };
    int ret;

    (void)usb;

    if (len) {
        if (!data || data_in)
            return -EOPNOTSUPP;
        /* The T8030 sequence only uses a no-data DFU request here. */
        return -EOPNOTSUPP;
    }

    if (!setup)
        return -EINVAL;
    if (g_host->xfer_enq + 2 > XHCI_XFER_TRBS) {
        host_set_detail("transfer ring full before control request");
        return -EOVERFLOW;
    }

    memcpy(setup_dw, setup, XHCI_SETUP_LEN);
    ret = host_xfer_add(setup_dw[0], setup_dw[1],
                        TRB_LEN(XHCI_SETUP_LEN) | TRB_TX_TYPE(0),
                        TRB_TYPE(TRB_TYPE_SETUP) | TRB_IDT);
    if (ret)
        return ret;
    ret = host_xfer_add(0, 0, 0,
                        TRB_TYPE(TRB_TYPE_STATUS) | TRB_DIR_IN | TRB_IOC);
    if (ret)
        return ret;
    host_ring_slot();
    return host_wait_transfer();
}

static int host_reset_device(u32 slot_id)
{
    struct xhci_trb trb = { 0 };
    int ret;

    trb.field[3] = TRB_TYPE(TRB_TYPE_RESET_DEVICE) | TRB_SLOT(slot_id);
    ret = host_cmd_submit(&trb, NULL);
    if (ret)
        return ret;
    return 0;
}

static int host_address_device(u32 slot_id, u32 port, u32 speed)
{
    struct xhci_trb trb = { 0 };
    u32 *input;
    u32 *slot;
    u32 *ep0;
    u64 deq;
    int ret;

    if (slot_id > g_host->max_slots)
        return -EINVAL;

    memset(g_host->dev_ctx, 0, 32 * g_host->ctx_size);
    memset(g_host->input_ctx, 0, 32 + 2 * g_host->ctx_size);

    input = g_host->input_ctx;
    input[0] = 0;
    input[1] = SLOT_FLAG | EP0_FLAG;

    slot = input + 8;
    slot[0] = DEV_SPEED(speed) | LAST_CTX(1);
    slot[1] = ROOT_HUB_PORT(port);
    slot[2] = 0;
    slot[3] = 0;

    ep0 = input + 8 + g_host->ctx_size / 4;
    ep0[0] = 0;
    ep0[1] = ERR_COUNT(3) | EP_TYPE(CTRL_EP) | MAX_PACKET(XHCI_EP0_MAXPACKET);
    deq = g_host->xfer_dma | 1;
    ep0[2] = (u32)deq;
    ep0[3] = (u32)(deq >> 32);
    ep0[4] = 0;

    g_host->dcbaa[slot_id] = g_host->dev_ctx_dma;
    g_host->xfer_enq = 0;
    wmb();

    trb.field[0] = (u32)g_host->input_dma;
    trb.field[1] = (u32)(g_host->input_dma >> 32);
    trb.field[3] = TRB_TYPE(TRB_TYPE_ADDRESS_DEVICE) | TRB_SLOT(slot_id);

    ret = host_cmd_submit(&trb, NULL);
    if (ret)
        return ret;

    g_host->slot_id = slot_id;
    g_host->port = port;
    g_host->speed = speed;
    return 0;
}

static int host_reset_ep0(struct se2020_usb *usb)
{
    struct xhci_short_host *h = (struct xhci_short_host *)usb;
    int ret;

    /* The public sequence calls a bus reset/reopen here. Reset Device resets
     * the slot and EP0; Address Device then restores its transfer ring. */
    ret = host_reset_device(h->slot_id);
    if (ret) {
        host_set_detail("Reset Device failed: %d", ret);
        return ret;
    }

    ret = host_address_device(h->slot_id, h->port, h->speed);
    if (ret)
        host_set_detail("re-address failed: %d", ret);
    return ret;
}

static void host_sleep_us(struct se2020_usb *usb, unsigned int usec)
{
    if (usec < 1000)
        udelay(usec);
    else
        usleep_range(usec, usec + 50);
}

static const struct se2020_usb_ops host_ops = {
    .setup_short = host_setup_short,
    .setup8 = host_setup8,
    .control = host_control,
    .out_data1 = host_out_data1,
    .reset_ep0 = host_reset_ep0,
    .sleep_us = host_sleep_us,
};

static int host_find_port(struct xhci_short_host *h)
{
    u32 p;

    if (port > 0 && (u32)port <= h->max_ports) {
        h->port = port;
        return 0;
    }

    for (p = 1; p <= h->max_ports; p++) {
        u32 portsc = readl(h->op + XHCI_PORTS + (p - 1) * 0x10);

        if (portsc & PORTSC_CCS) {
            h->port = p;
            return 0;
        }
    }

    return -ENODEV;
}

static int host_port_reset(struct xhci_short_host *h)
{
    u32 off;
    u32 portsc;
    int i;

    if (!h->port) {
        int ret = host_find_port(h);
        if (ret)
            return ret;
    }

    off = XHCI_PORTS + (h->port - 1) * 0x10;
    portsc = readl(h->op + off);
    if (!(portsc & PORTSC_CCS)) {
        host_set_detail("port %u has no connected device", h->port);
        return -ENODEV;
    }

    if (!(portsc & PORTSC_PP)) {
        portsc |= PORTSC_PP;
        writel(portsc, h->op + off);
        msleep(20);
        portsc = readl(h->op + off);
    }

    portsc |= PORTSC_PR;
    writel(portsc, h->op + off);

    for (i = 0; i < 750; i++) {
        msleep(1);
        portsc = readl(h->op + off);
        if (!(portsc & PORTSC_PR) && (portsc & PORTSC_PRC))
            break;
    }

    if (portsc & PORTSC_PR) {
        host_set_detail("port %u reset timed out", h->port);
        return -ETIMEDOUT;
    }

    writel(portsc | PORTSC_PRC | PORTSC_CSC | PORTSC_PEC |
           PORTSC_WRC | PORTSC_PLC | PORTSC_OCC, h->op + off);
    msleep(20);
    portsc = readl(h->op + off);
    h->portsc = portsc;
    h->speed = (portsc >> PORTSC_SPEED_SHIFT) & PORTSC_SPEED_MASK;

    if (!h->speed) {
        host_set_detail("port %u has no usable speed", h->port);
        return -EIO;
    }

    host_set_detail("port %u speed %u", h->port, h->speed);
    return 0;
}

struct host_dfu_match {
    struct pci_dev *pdev;
    struct usb_device *found;
};

static int host_match_dfu(struct usb_device *udev, void *data)
{
    struct host_dfu_match *match = data;
    struct device *dev;

    if (le16_to_cpu(udev->descriptor.idVendor) != 0x05ac ||
        le16_to_cpu(udev->descriptor.idProduct) != 0x1227)
        return 0;

    for (dev = udev->dev.parent; dev; dev = dev->parent) {
        if (!dev_is_pci(dev))
            continue;
        if (dev == &match->pdev->dev) {
            match->found = udev;
            return 1;
        }
        break;
    }

    return 0;
}

static struct pci_dev *host_choose_controller(void)
{
    struct pci_dev *pdev;

    if (bdf && *bdf) {
        unsigned int domain, bus, slot, fn;

        if (sscanf(bdf, "%x:%x:%x.%x", &domain, &bus, &slot, &fn) != 4) {
            host_set_detail("bdf must be domain:bus:slot.function");
            return NULL;
        }
        pdev = pci_get_domain_bus_and_slot(domain, bus, PCI_DEVFN(slot, fn));
        if (!pdev) {
            host_set_detail("no PCI device %s", bdf);
            return NULL;
        }
        if ((pdev->class & 0xffffff) != PCI_CLASS_SERIAL_USB_XHCI) {
            host_set_detail("%s is not an xHCI controller", bdf);
            pci_dev_put(pdev);
            return NULL;
        }
        return pdev;
    }

    for (pdev = pci_get_class(PCI_CLASS_SERIAL_USB_XHCI, NULL); pdev; ) {
        struct host_dfu_match match = { .pdev = pdev };
        struct pci_dev *next;

        usb_for_each_dev(&match, host_match_dfu);
        if (match.found)
            return pdev;
        next = pci_get_class(PCI_CLASS_SERIAL_USB_XHCI, pdev);
        pci_dev_put(pdev);
        pdev = next;
    }

    host_set_detail("no xHCI controller owns the Apple DFU device (05ac:1227)");
    return NULL;
}

static int host_take(struct xhci_short_host *h)
{
    struct pci_dev *pdev;
    int ret;

    pdev = host_choose_controller();
    if (!pdev)
        return -ENODEV;
    h->pdev = pdev;

    if (pdev->dev.driver) {
        device_release_driver(&pdev->dev);
        msleep(150);
    }

    pci_set_master(pdev);
    if (pci_request_region(pdev, 0, "se2020_xhci") == 0)
        h->region_requested = true;
    else
        dev_warn(&pdev->dev, "BAR0 was already requested; mapping anyway\n");

    h->base = pci_iomap(pdev, 0, 0);
    if (!h->base) {
        host_set_detail("pci_iomap(BAR0) failed");
        return -ENOMEM;
    }

    ret = dma_set_mask_and_coherent(&pdev->dev, DMA_BIT_MASK(64));
    if (ret)
        ret = dma_set_mask_and_coherent(&pdev->dev, DMA_BIT_MASK(32));
    if (ret) {
        host_set_detail("DMA mask failed: %d", ret);
        return ret;
    }

    return 0;
}

static int host_alloc(struct xhci_short_host *h, size_t bytes, u64 *dma,
                      void **ptr)
{
    void *p = dma_alloc_coherent(&h->pdev->dev, bytes, (dma_addr_t *)dma,
                                GFP_KERNEL);

    if (!p) {
        host_set_detail("DMA allocation %zu failed", bytes);
        return -ENOMEM;
    }
    memset(p, 0, bytes);
    *ptr = p;
    return 0;
}

static int host_initialize(struct xhci_short_host *h)
{
    u32 caplength;
    u32 hcsparams1;
    u32 hccparams1;
    u32 rtsoff;
    u32 dboff;
    int ret;
    int i;

    caplength = readb(h->base + XHCI_CAPLENGTH);
    if (caplength < 0x20) {
        host_set_detail("bad CAPLENGTH %u", caplength);
        return -EIO;
    }

    hcsparams1 = readl(h->base + XHCI_HCSPARAMS1);
    h->max_slots = hcsparams1 & 0xff;
    h->max_ports = (hcsparams1 >> 24) & 0xff;
    hccparams1 = readl(h->base + XHCI_HCCPARAMS1);

    if (!h->max_slots || !h->max_ports) {
        host_set_detail("invalid xHCI slots=%u ports=%u", h->max_slots,
                        h->max_ports);
        return -EIO;
    }
    h->ctx_size = (hccparams1 & XHCI_HCC_CSZ) ? 64 : 32;

    h->op = h->base + caplength;
    rtsoff = readl(h->base + XHCI_RTSOFF);
    dboff = readl(h->base + XHCI_DBOFF);
    h->rt = h->base + rtsoff;
    h->db = h->base + dboff;

    for (i = 0; i < 1000; i++) {
        if (!(host_read(XHCI_USBSTS) & XHCI_STS_CNR))
            break;
        udelay(100);
    }
    if (host_read(XHCI_USBSTS) & XHCI_STS_CNR) {
        host_set_detail("controller not ready after reset");
        return -ETIMEDOUT;
    }

    host_write(host_read(XHCI_USBCMD) & ~XHCI_CMD_RUN, XHCI_USBCMD);
    for (i = 0; i < 1000; i++) {
        if (host_read(XHCI_USBSTS) & XHCI_STS_HALT)
            break;
        udelay(100);
    }

    ret = host_alloc(h, (h->max_slots + 1) * sizeof(u64), &h->dcbaa_dma,
                     (void **)&h->dcbaa);
    if (ret)
        return ret;
    ret = host_alloc(h, XHCI_CMD_TRBS * sizeof(struct xhci_trb), &h->cmd_dma,
                     (void **)&h->cmd_ring);
    if (ret)
        return ret;
    ret = host_alloc(h, XHCI_EVT_TRBS * sizeof(struct xhci_trb), &h->evt_dma,
                     (void **)&h->evt_ring);
    if (ret)
        return ret;
    ret = host_alloc(h, sizeof(struct xhci_erst_entry), &h->erst_dma,
                     (void **)&h->erst);
    if (ret)
        return ret;
    ret = host_alloc(h, XHCI_XFER_TRBS * sizeof(struct xhci_trb), &h->xfer_dma,
                     (void **)&h->xfer_ring);
    if (ret)
        return ret;
    ret = host_alloc(h, 32 + 2 * h->ctx_size, &h->input_dma,
                     (void **)&h->input_ctx);
    if (ret)
        return ret;
    ret = host_alloc(h, 32 * h->ctx_size, &h->dev_ctx_dma,
                     (void **)&h->dev_ctx);
    if (ret)
        return ret;

    h->cmd_enq = 0;
    h->cmd_cycle = 1;
    h->evt_deq = 0;
    h->evt_cycle = 1;
    h->xfer_enq = 0;

    h->erst[0].seg_addr = h->evt_dma;
    h->erst[0].seg_size = XHCI_EVT_TRBS;
    h->erst[0].rsvd = 0;

    host_write(h->max_slots, XHCI_CONFIG);

    host_write64(h->dcbaa_dma, XHCI_DCBAAP);
    host_write64(h->cmd_dma | TRB_CYCLE, XHCI_CRCR);

    writel(1, h->rt + XHCI_RT_IR0 + XHCI_ERSTSZ);
    writel((u32)(h->erst_dma >> 32), h->rt + XHCI_RT_IR0 + XHCI_ERSTBA + 4);
    writel((u32)h->erst_dma, h->rt + XHCI_RT_IR0 + XHCI_ERSTBA);
    writel((u32)(h->evt_dma >> 32), h->rt + XHCI_RT_IR0 + XHCI_ERDP + 4);
    writel((u32)h->evt_dma | BIT(3), h->rt + XHCI_RT_IR0 + XHCI_ERDP);
    writel(0, h->rt + XHCI_RT_IR0 + XHCI_IMAN);

    wmb();
    host_write(XHCI_CMD_RUN, XHCI_USBCMD);
    msleep(10);

    if (!h->port && port > 0)
        h->port = port;
    return 0;
}

static int host_enable_slot(struct xhci_short_host *h, u32 *slot)
{
    struct xhci_trb trb = { 0 };
    u32 sid = 0;
    int ret;

    trb.field[3] = TRB_TYPE(TRB_TYPE_ENABLE_SLOT);
    ret = host_cmd_submit(&trb, &sid);
    if (ret)
        return ret;
    if (!sid) {
        host_set_detail("Enable Slot returned slot 0");
        return -EIO;
    }
    *slot = sid;
    return 0;
}

static void host_free(struct xhci_short_host *h)
{
    if (!h)
        return;

    if (h->op)
        host_write(0, XHCI_USBCMD);

    if (h->dcbaa)
        dma_free_coherent(&h->pdev->dev, (h->max_slots + 1) * sizeof(u64),
                          h->dcbaa, h->dcbaa_dma);
    if (h->cmd_ring)
        dma_free_coherent(&h->pdev->dev, XHCI_CMD_TRBS * sizeof(struct xhci_trb),
                          h->cmd_ring, h->cmd_dma);
    if (h->evt_ring)
        dma_free_coherent(&h->pdev->dev, XHCI_EVT_TRBS * sizeof(struct xhci_trb),
                          h->evt_ring, h->evt_dma);
    if (h->erst)
        dma_free_coherent(&h->pdev->dev, sizeof(struct xhci_erst_entry),
                          h->erst, h->erst_dma);
    if (h->xfer_ring)
        dma_free_coherent(&h->pdev->dev,
                          XHCI_XFER_TRBS * sizeof(struct xhci_trb),
                          h->xfer_ring, h->xfer_dma);
    if (h->input_ctx)
        dma_free_coherent(&h->pdev->dev, 32 + 2 * h->ctx_size,
                          h->input_ctx, h->input_dma);
    if (h->dev_ctx)
        dma_free_coherent(&h->pdev->dev, 32 * h->ctx_size,
                          h->dev_ctx, h->dev_ctx_dma);

    if (h->base)
        pci_iounmap(h->pdev, h->base);
    if (h->region_requested)
        pci_release_region(h->pdev, 0);
    if (h->pdev) {
        if (!device_attach(&h->pdev->dev))
            dev_warn(&h->pdev->dev, "xhci_hcd did not rebind; modprobe xhci_pci may be needed\n");
        pci_dev_put(h->pdev);
    }
}

static int __init se2020_xhci_init(void)
{
    struct xhci_short_host *h;
    int ret;

    result = 0;
    host_set_detail("not run");
    h = kzalloc(sizeof(*h), GFP_KERNEL);
    if (!h)
        return -ENOMEM;
    h->ctx_size = 32;
    h->mode = mode;
    h->timeout_ms = timeout_ms > 0 ? timeout_ms : 15000;
    g_host = h;

    ret = host_take(h);
    if (ret)
        goto out;

    ret = host_initialize(h);
    if (ret)
        goto out;

    ret = host_port_reset(h);
    if (ret)
        goto out;

    ret = host_enable_slot(h, &h->slot_id);
    if (ret)
        goto out;

    ret = host_address_device(h->slot_id, h->port, h->speed);
    if (ret) {
        host_set_detail("Address Device failed on %s: %d",
                        pci_name(h->pdev), ret);
        goto out;
    }

    if (h->mode == 2) {
        result = 3;
        host_set_detail("addressed %s port %u speed %u (%u-byte contexts, diagnostic only)",
                        pci_name(h->pdev), h->port, h->speed,
                        h->ctx_size);
        goto out;
    }

    ret = t8030_exploit_run((struct se2020_usb *)h, &host_ops);
    if (ret) {
        result = ret < 0 ? ret : -ret;
        host_set_detail("T8030 sequence returned %d", ret);
    } else {
        result = 1;
        host_set_detail("short-setup sequence sent on %s port %u speed %u (%u-byte contexts)",
                        pci_name(h->pdev), h->port, h->speed,
                        h->ctx_size);
    }

out:
    if (result == 0 && ret)
        result = ret;
    host_free(h);
    g_host = NULL;
    kfree(h);
    /* Always load successfully so the result parameter can be read. */
    return 0;
}

static void __exit se2020_xhci_exit(void)
{
}

module_init(se2020_xhci_init);
module_exit(se2020_xhci_exit);

MODULE_AUTHOR("se2020-linux-pocket contributors");
MODULE_DESCRIPTION("PC-only xHCI short Setup trigger for iPhone SE 2020 (D79/A13)");
MODULE_LICENSE("GPL");
