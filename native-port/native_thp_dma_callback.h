#ifndef FE10_NATIVE_THP_DMA_CALLBACK_H
#define FE10_NATIVE_THP_DMA_CALLBACK_H

typedef void (*Fe10ThpDmaCallback)(void);

#ifdef __cplusplus
extern "C" {
#endif
Fe10ThpDmaCallback fn_802BCD60(Fe10ThpDmaCallback);
extern Fe10ThpDmaCallback lbl_804CBF60;
#ifdef __cplusplus
}
#endif

#endif
