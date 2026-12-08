#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline off
#pragma dont_inline reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma fp_hardware on
#pragma inline_depth(3)
#pragma push
#pragma inline_depth(3)
#pragma auto_inline on
#pragma pop
#pragma push
#pragma inline_depth(4)
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma use_lmw_stmw on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma push
#pragma dont_inline off
#pragma push
#pragma opt_loop_invariants off
#pragma pop
#pragma push
#pragma opt_propagation off
#pragma pop
#pragma optimization_level 3
#pragma optimization_level reset
extern float lbl_804CCAB0;

void fn_8000D228(float t, struct NAnm* o, struct NTrack* tr, int frame, struct NXf* out)
{
    
    int i;
    if (((unsigned*)o)[3] & 16) {
        char *c = *(char**)((char*)o+0x24) + ((unsigned*)tr)[2] * 12;
        for (i=0; i<(int)((unsigned*)tr)[3]; i++, c+=12) {
            unsigned *keys=*(unsigned**)((char*)o+0x2c)+*(int*)(c+8);
            int count=*(unsigned short*)(c+6), lo=0, hi=count-1, idx, shift=(unsigned char)c[2];
            float value;
                short *p=(short*)keys;
                if(frame >= p[hi*2]) value=p[hi*2+1];
                else if(frame < p[0]) value=p[1];
                else {
                    if (!count) idx = -1;
                    else while(lo<=hi) {
                        idx=lo+((hi-lo)>>1);
                        if((unsigned short)p[idx*2]< frame) lo=idx+1;
                        else if((unsigned short)p[idx*2]>frame) hi=idx-1;
                        else break;
                    }
                    if(lo>hi) idx=hi < 0 ? -1 : lo > count-1 ? count-1 : p[lo*2] > frame ? lo-1 : lo;
                    p+=2*idx;
                    value=p[1]+(p[3]-p[1])*(t-p[0])/(p[2]-p[0]);
                }
            ((float*)out)[*(unsigned short*)c]=value/(1<<shift);
        }
    } else if (((unsigned*)o)[3] & 32) {
        char *c = *(char**)((char*)o+0x24) + ((unsigned*)tr)[2] * 12;
        for (i=0; i<(int)((unsigned*)tr)[3]; i++, c+=12) {
            unsigned *keys=*(unsigned**)((char*)o+0x2c)+*(int*)(c+8);
            int count=*(unsigned short*)(c+6), lo=0, hi=count-1, idx, shift=(unsigned char)c[2];
            float value;
                if((unsigned)frame >= keys[hi]>>20) idx=count-1;
                else if((unsigned)frame < keys[0]>>20) idx=0;
                else {
                    if (!count) idx = -1;
                    else while(lo<=hi) {
                        int key;
                        idx=lo+((hi-lo)>>1);
                        key=keys[idx]>>20;
                        if(key< frame) lo=idx+1;
                        else if(key>frame) hi=idx-1;
                        else break;
                    }
                    if(lo>hi) idx=hi < 0 ? -1 : lo > count-1 ? count-1 : (keys[lo] >> 20) > (unsigned)frame ? lo-1 : lo;
                    {
                        unsigned a=keys[idx], b=keys[idx+1];
                        float av=(int)((a&0x7ffff)-(a&0x80000)), bv=(int)((b&0x7ffff)-(b&0x80000));
                        float af=a>>20, bf=b>>20;
                        value=av+(bv-av)*(t-af)/(bf-af);
                    }
                    goto store_value;
                }
                value=(int)((keys[idx]&0x7ffff)-(keys[idx]&0x80000));
store_value:
            ((float*)out)[*(unsigned short*)c]=value/(1<<shift);
        }
    } else {
        int *c=*(int**)((char*)o+0x24)+((unsigned*)tr)[2]*5;
        for(i=0;i<(int)((unsigned*)tr)[3];i++,c+=5) {
            float value;
            if(!c[1]) value=*(float*)(c+4);
            else {
                int idx=(*(short**)((char*)o+0x28))[(int)t+c[2]];
                int *key=*(int**)((char*)o+0x2c)+4*c[3];
                float start;
                if(idx<0) { start=0.0f; value=*(float*)(c+4); }
                else {
                    key = &key[idx*4];
                    start=key[0];
                    value=*(float*)(key+1);
                    key+=4;
                }
                if(idx!=c[1]-1) {
                    float end=key[0], delta=*(float*)(key+1)-value, span=end-start;
                    float u=(t-start)/span;
                    switch(c[0]) { case 27: case 28: case 29: case 30: {
                        float slope=*(float*)(key+3);
                        if(slope<lbl_804CCAB0) {
                            float u2=u*u,u3=u2*u;
                            value+=((-2.0f*u3+3.0f*u2)*delta+(u+(u3-2.0f*u2))*(span * *(float*)(key+2)))+(u3-u2)*(span*slope);
                        }
                    } break; default: value+=delta*u; break; }
                }
            }
            ((float*)out)[c[0]]=value;
        }
    }
}
