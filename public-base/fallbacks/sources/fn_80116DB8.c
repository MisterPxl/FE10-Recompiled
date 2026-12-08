#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma optimization_level 1
#pragma pop
#pragma global_optimizer reset
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop

int fn_80116DB8(char *map, signed char x, signed char y, signed char nx, signed char ny)
{
 unsigned char direction;
 int dx=x-nx, dy=y-ny;
 if ((dx<0?-dx:dx)+(dy<0?-dy:dy)!=1) return 0;
 if(x<nx) direction=2;
 else if(x>nx) direction=1;
 else if(y<ny) direction=4;
 else if(y>ny) direction=8;
 else direction=0x40;
 return ((*(unsigned short *)(map+0x508E + 2*(x+y*64)) & direction)!=0)!=0;
}
