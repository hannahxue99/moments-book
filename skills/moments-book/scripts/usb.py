import ctypes as c,os,pathlib
from pathlib import Path
os.umask(0o077)
lib=c.CDLL('/opt/homebrew/lib/libimobiledevice-1.0.dylib')
def check(n):
    if n: raise OSError(n,'USB AFC')
class USB:
    def __init__(self):
        self.d=c.c_void_p();self.a=c.c_void_p()
        check(lib.idevice_new_with_options(c.byref(self.d),None,1))
        value=c.c_char_p()
        check(lib.idevice_get_udid(self.d,c.byref(value)))
        import hashlib
        self.device=hashlib.sha256(value.value).hexdigest()
        check(lib.afc_client_start_service(self.d,c.byref(self.a),b'Photobook'))
    def close(self):
        lib.afc_client_free(self.a);lib.idevice_free(self.d)
    def entries(self,path,info=False):
        res=c.POINTER(c.c_char_p)()
        check((lib.afc_get_file_info if info else lib.afc_read_directory)(self.a,path.encode(),c.byref(res)))
        v=[]
        while res[len(v)]:v.append(res[len(v)].decode())
        lib.afc_dictionary_free(res)
        return dict(zip(v[::2],v[1::2])) if info else [s for s in v if s not in ('.','..')]
    def size(self,path):return int(self.entries(path,True)['st_size'])
    def read(self,path,n=None,offset=0):
        h=c.c_uint64()
        check(lib.afc_file_open(self.a,path.encode(),1,c.byref(h)))
        try:
            if offset:check(lib.afc_file_seek(self.a,h,c.c_int64(offset),0))
            if n is None:n=self.size(path)
            data=bytearray(n)
            i=0
            while i<n:
                got=c.c_uint32()
                check(lib.afc_file_read(self.a,h,c.byref(c.c_char.from_buffer(data,i)),min(n-i,512*1024),c.byref(got)))
                if got.value==0:raise EOFError(i,n)
                i+=got.value
            return data
        finally:lib.afc_file_close(self.a,h)
