#ifndef SE2020_XHCI_SHORT_H
#define SE2020_XHCI_SHORT_H

#include <linux/stddef.h>
#include <linux/types.h>

struct se2020_usb;

struct se2020_usb_ops {
    /* A device request with a short Setup Stage data packet (usually 4 bytes). */
    int (*setup_short)(struct se2020_usb *usb, const void *setup, size_t len);
    /* A normal 8-byte device request. */
    int (*setup8)(struct se2020_usb *usb, const void *setup);
    /* An 8-byte request with a data stage (IN or OUT). */
    int (*control)(struct se2020_usb *usb, const void *setup, void *data,
                   size_t len, bool data_in);
    /* Raw OUT data, used by the usbliter8 reset_dma_buf operation. The xHCI
     * backend can only provide a best-effort control-transfer approximation. */
    int (*out_data1)(struct se2020_usb *usb, const void *data, size_t len);
    /* Reset the port and address EP0 again. */
    int (*reset_ep0)(struct se2020_usb *usb);
    void (*sleep_us)(struct se2020_usb *usb, unsigned int usec);
};

int t8030_exploit_run(struct se2020_usb *usb, const struct se2020_usb_ops *ops);

#endif
