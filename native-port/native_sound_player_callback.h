#ifndef FE10_NATIVE_SOUND_PLAYER_CALLBACK_H
#define FE10_NATIVE_SOUND_PLAYER_CALLBACK_H

typedef int (*Fe10SoundPlayerCallback)(void *player);

#ifdef __cplusplus
extern "C" {
#endif
extern Fe10SoundPlayerCallback lbl_804CBFF4;
Fe10SoundPlayerCallback fn_80257C18(Fe10SoundPlayerCallback);
int fn_800CD7F4(void *player);
#ifdef __cplusplus
}
#endif

#endif
