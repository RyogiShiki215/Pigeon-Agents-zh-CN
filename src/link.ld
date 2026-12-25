ENTRY(zh_layout)
SECTIONS
{
  .text 0x145b0f000 : { *(.begin) *(.text*) }
  .rdata ALIGN(4096) : { *(.rdata*) *(.xdata*) }
  .pdata ALIGN(4096) : { *(.pdata*) }
  /DISCARD/ : { *(.bss*) *(.data*) *(.debug*) *(.comment*) *(.eh_frame*) }
}
