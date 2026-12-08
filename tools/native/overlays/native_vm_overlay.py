"""Use the native window for addresses carried in four-byte VM words."""

from native_call_overlay import Edit, GAME, automatic


def vm_edits(edit: Edit) -> None:
    vm = GAME / 'rR_80175E5C/fn_801D0EC0.cpp'
    edit(vm, '#define Push(v) (*vm->sp++ = (v))',
         'static inline int addressWord(const void* address) { return (int)fe10_c32(address); }\n'
         'static inline int* wordAddress(int value) { return (int*)fe10_p32((u32)value); }\n\n'
         '#define Push(v) (*vm->sp++ = (v))')
    for array, index in (
        ('vm->locals', 'Fetch8()'), ('vm->locals', 'Fetch16()'),
        ('lbl_804CB6A8', 'k'), ('lbl_804CB6A8', 'Fetch16()'),
    ):
        cell = f'{array}[{index}]'
        edit(vm, f'Push((int)&{cell});', f'Push(addressWord(&{cell}));')
        edit(vm, f'Push((int)(&{cell} + i));', f'Push(addressWord(&{cell} + i));')
        edit(vm, f'Push(((int*){cell})[i]);', f'Push(wordAddress({cell})[i]);')
        edit(vm, f'Push((int)&((int*){cell})[i]);', f'Push(addressWord(wordAddress({cell}) + i));')
    edit(vm, 'Push(*(int*)s[-1]);', 'Push(*wordAddress(s[-1]));')
    edit(vm, '*(int*)Pop() = v;', '*wordAddress(Pop()) = v;')
    edit(vm, 'int v = *(int*)*(vm->sp - 1);', 'int v = *wordAddress(vm->sp[-1]);')
    edit(vm, '*(int*)*vm->sp = v', '*wordAddress(*vm->sp) = v')
    for target, pointer_type, value in (
        ('locals', 'int*', '*vm->sp--'),
        ('fn', 'u8*', '*vm->sp--'),
        ('pc', 'u8*', '*vm->sp'),
    ):
        edit(vm, f'vm->{target} = ({pointer_type}){value};',
             f'vm->{target} = ({pointer_type})fe10_p32((u32)({value}));')

    frame = GAME / 'rF_8017F400/fn_801D0D58.cpp'
    for name in ('pc', 'fn', 'locals'):
        edit(frame, f'PU((int)vm->{name});', f'PU((int)fe10_c32(vm->{name}));')
    edit(frame, '(int)(lbl_804CB6A8 + F(F(fn, u8*, 8), u16, 0x20))',
         '(int)fe10_c32(lbl_804CB6A8 + F(F(fn, u8*, 8), u16, 0x20))')


def command_edits(edit: Edit) -> None:
    scripts = GAME / 'rD_8008E3B4'
    path = scripts / 'fn_8008E3B4.c'
    # This command takes a numeric army index. The engine passes it to both functions as an index.
    edit(path, 'fn_8008F9DC(int id, void* x)', 'fn_8008F9DC(int id, int x)')
    edit(path, 'fn_8012D290(NULL)', 'fn_8012D290(0)')
    edit(scripts / 'fn_80091E38.c', 'fn_8008F9DC(int, void *);', 'fn_8008F9DC(int, int);')
    for name in ('8002545C', '8002563C', '80025660'):
        edit(automatic(name), f'fn_{name}(s32 arg0)', f'fn_{name}(void *arg0)')
