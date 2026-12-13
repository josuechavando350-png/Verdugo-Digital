"""Deny INET sockets in the worker and its descendants, including native modules.
The explicit asset installer runs separately before any private project is read.
"""
import ctypes as c
import errno
import os
import socket
import sys

def verify():
    for family in (socket.AF_INET,socket.AF_INET6):
        try:
            with socket.socket(family,socket.SOCK_STREAM):
                raise RuntimeError('No hay aislamiento de red')
        except PermissionError as e:
            if e.errno!=errno.EACCES:
                raise

def isolate():
    if sys.platform!='linux':
        raise RuntimeError('Se requiere el perfil Linux con libseccomp')
    for key in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','http_proxy','https_proxy','all_proxy'):
        os.environ.pop(key,None)
    os.environ.update(HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',DO_NOT_TRACK='1',
                      TRANSFORMERS_OFFLINE='1',WRANGLER_SEND_METRICS='false',ORT_DISABLE_TELEMETRY='1')
    lib=c.CDLL('libseccomp.so.2')
    class Arg(c.Structure):
        _fields_=[('index',c.c_uint),('cmp',c.c_int),('a',c.c_uint64),('b',c.c_uint64)]
    lib.seccomp_init.argtypes=[c.c_uint32]
    lib.seccomp_init.restype=c.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes=[c.c_char_p]
    lib.seccomp_rule_add_array.argtypes=[c.c_void_p,c.c_uint32,c.c_int,c.c_uint,c.POINTER(Arg)]
    lib.seccomp_load.argtypes=[c.c_void_p]
    lib.seccomp_release.argtypes=[c.c_void_p]
    lib.seccomp_release.restype=None
    ctx=lib.seccomp_init(0x7fff0000) # SCMP_ACT_ALLOW
    if not ctx:
        raise RuntimeError('No se pudo preparar el aislamiento')
    try:
        # The filter propagates across fork/exec. Allow only local IPC sockets.
        rule=Arg(0,1,socket.AF_UNIX,0) # SCMP_CMP_NE
        syscall=lib.seccomp_syscall_resolve_name(b'socket')
        if syscall<0 or lib.seccomp_rule_add_array(ctx,0x50000|errno.EACCES,syscall,1,c.byref(rule))!=0:
            raise RuntimeError('Filtro de red inválido')
        if lib.seccomp_load(ctx)!=0:
            raise RuntimeError('No se pudo restringir la red')
    finally:
        lib.seccomp_release(ctx)
    verify()
