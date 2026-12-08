/* The GameCube memory card slots, empty on Windows.
 *
 * FE10 uses CARD for two things (callers in main.dol: docs/porting-notes.md, section 9.11):
 * - the import of Path of Radiance's clear data (fn_80079D90 and fn_800799AC: probe, mount, check, open,
 *   status, read, close, unmount; fn_801958D0 polls the slot from the file menu);
 * - the seed of the game's random generator, which adds the card's serial number when one is present
 *   (fn_80106B84 and fn_801062C0).
 * CARDInit is the bridge's (display.c). Here every slot answers CARD_RESULT_NOCARD, as a console with no
 * card does: the import reports that no card is inserted and the seed keeps its other terms. A failed
 * asynchronous call returns its error at once and never calls its callback, as in the SDK. */

#include <stdint.h>

/* CARDResult (dolphin/card.h). */
enum { CARD_RESULT_NOCARD = -3 };

/* CARDGetResultCode(chan). */
int32_t fn_802F1C8C(int32_t chan) { (void)chan; return CARD_RESULT_NOCARD; }

/* CARDCheckAsync(chan, callback). */
int32_t fn_802F4224(int32_t chan, void *callback) { (void)chan; (void)callback; return CARD_RESULT_NOCARD; }

/* CARDProbeEx(chan, memSize, sectorSize): the sizes are left alone. */
int32_t fn_802F4318(int32_t chan, void *mem_size, void *sector_size)
{
    (void)chan; (void)mem_size; (void)sector_size;
    return CARD_RESULT_NOCARD;
}

/* CARDMountAsync(chan, workArea, detachCallback, attachCallback). */
int32_t fn_802F4A64(int32_t chan, void *work_area, void *detach_callback, void *attach_callback)
{
    (void)chan; (void)work_area; (void)detach_callback; (void)attach_callback;
    return CARD_RESULT_NOCARD;
}

/* CARDUnmount(chan). */
int32_t fn_802F4C08(int32_t chan) { (void)chan; return CARD_RESULT_NOCARD; }

/* CARDFastOpen(chan, fileNo, fileInfo). */
int32_t fn_802F4E04(int32_t chan, int32_t file_number, void *file_info)
{
    (void)chan; (void)file_number; (void)file_info;
    return CARD_RESULT_NOCARD;
}

/* CARDClose(fileInfo). */
int32_t fn_802F4FE8(void *file_info) { (void)file_info; return CARD_RESULT_NOCARD; }

/* CARDReadAsync(fileInfo, buffer, length, offset, callback). */
int32_t fn_802F531C(void *file_info, void *buffer, int32_t length, int32_t offset, void *callback)
{
    (void)file_info; (void)buffer; (void)length; (void)offset; (void)callback;
    return CARD_RESULT_NOCARD;
}

/* CARDGetStatus(chan, fileNo, status). */
int32_t fn_802F55B0(int32_t chan, int32_t file_number, void *status)
{
    (void)chan; (void)file_number; (void)status;
    return CARD_RESULT_NOCARD;
}

/* CARDGetSerialNo(chan, serialNo): the serial number is left alone. */
int32_t fn_802F56CC(int32_t chan, uint64_t *serial_number)
{
    (void)chan; (void)serial_number;
    return CARD_RESULT_NOCARD;
}
