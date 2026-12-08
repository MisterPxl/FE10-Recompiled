/* The Wii's HOME button menu (HBM), replaced by nothing on Windows.
 *
 * The game creates the menu at boot (fn_8028B84C: HBMCreate, HBMSetAdjustFlag, HBMCreateSound) and runs it
 * when the player presses HOME (fn_8028A88C: HBMInit, then HBMCalc, HBMDraw and HBMUpdateSound each frame
 * until HBMCalc returns a button). fn_8028A7C8 then reads HBMGetSelectBtnNum: 1 returns to the Wii Menu,
 * 2 resets, anything else resumes the game.
 *
 * Here the menu has no layout, sound or picture. It closes on its first frame with the HOME button itself,
 * which resumes the game. The original library (lib/ogws/src/homebuttonMiniLib and the lyt_hbm, ut_hbm and
 * math_hbm units) is meant to replace this file once it is compiled for the host.
 */

/* HBMSelectBtnNum (homebuttonMiniLib/HBMTypes.h). */
enum { HBM_SELECT_HOMEBTN = 0 };

void fn_80348A48(const void *info) { (void)info; }                          /* HBMCreate */
void fn_80348B98(void) {}                                                   /* HBMInit */
int fn_80348BCC(const void *controllers) { (void)controllers; return HBM_SELECT_HOMEBTN; } /* HBMCalc */
void fn_80348C1C(void) {}                                                   /* HBMDraw */
int fn_80348D78(void) { return HBM_SELECT_HOMEBTN; }                        /* HBMGetSelectBtnNum */
void fn_80348D9C(int flag) { (void)flag; }                                  /* HBMSetAdjustFlag */

/* HBMCreateSound(soundData, memBuf, memSize): the buffers stay the game's. */
void fn_80348DAC(void *sound_data, void *buffer, unsigned int size)
{
    (void)sound_data; (void)buffer; (void)size;
}

void fn_80348DB0(void) {}                                                   /* HBMUpdateSound */
