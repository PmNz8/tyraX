"""Convert only the EE model stream. All source meshes and captures remain immutable."""
import struct

def compact(raw):
    magic,dim,n,w,t,flag=struct.unpack_from('<6I',raw)
    assert magic==0x1838424c and not flag
    at=64+dim*dim+2*1024+131072+((24*n+63)//64)*64+((32*t+63)//64)*64
    assert len(raw)==at+((24*w+63)//64)*64
    dst=bytearray(raw[:at])
    struct.pack_into('<I',dst,20,16)
    for k in range(w):
        x,y,z,a=struct.unpack_from('<4f',raw,at+24*k)
        dst+=struct.pack('<4h',round(x*512),round(y*512),round(z*512),round(a*8192))
        dst+=raw[at+24*k+16:at+24*k+24]
    dst+=bytes((-len(dst))%64)
    assert len(dst)==at+((16*w+63)//64)*64
    return bytes(dst)
