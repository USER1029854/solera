import json, urllib.request, urllib.error, sys, time

RPCS = {
    'plume': 'https://rpc.plume.org',
    'hemi': 'https://rpc.hemi.network/rpc',
    'bsc': 'https://bsc-mainnet.nodereal.io/v1/27c0a27fa48d4b1ca62b29c007804993',
    'eth': 'https://eth.llamarpc.com',
}
CHAINIDS = {'plume':98866,'hemi':43111,'bsc':56,'eth':1}
ETHERSCAN_KEY='R6PYYNEX4CNFAXX4YX3K8W4NXSBGGG4QGJ'
BLOCKSCOUT_KEY='proapi_CXlzRYJyLN9T7Uxugw1KTDV51rjzCrMXVSKTfyf5Tn5CUzrqEWYCSWcXQUiKfmNB_fNH9s'

def rpc(chain, method, params, tries=4):
    url=RPCS[chain]
    data=json.dumps({"jsonrpc":"2.0","method":method,"params":params,"id":1}).encode()
    last=None
    for i in range(tries):
        try:
            req=urllib.request.Request(url,data=data,headers={'Content-Type':'application/json','User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'})
            r=urllib.request.urlopen(req,timeout=30)
            j=json.loads(r.read())
            if 'error' in j: 
                return {'__error__': j['error']}
            return j.get('result')
        except Exception as e:
            last=e; time.sleep(1.5*(i+1))
    return {'__error__': str(last)}

def code(chain, addr): return rpc(chain,'eth_getCode',[addr,'latest'])
def call(chain, to, data, blk='latest'): return rpc(chain,'eth_call',[{'to':to,'data':data},blk])
def sload(chain, addr, slot, blk='latest'):
    if isinstance(slot,int): slot=hex(slot)
    return rpc(chain,'eth_getStorageAt',[addr,slot,blk])
def balance(chain, addr): return rpc(chain,'eth_getBalance',[addr,'latest'])

# --- ABI encoding helpers (minimal) ---
from eth_hash_fallback import keccak
def selector(sig): return '0x'+keccak(sig.encode())[:4].hex()
def enc_addr(a): return a.lower().replace('0x','').rjust(64,'0')
def enc_uint(n): return hex(n)[2:].rjust(64,'0')

def call_sig(chain, to, sig, args_hex='', blk='latest'):
    data=selector(sig)+args_hex
    return call(chain,to,data,blk)

def dec_addr(hexstr):
    if not hexstr or hexstr=='0x' or isinstance(hexstr,dict): return None
    return '0x'+hexstr[-40:]
def dec_uint(hexstr):
    if not hexstr or hexstr=='0x' or isinstance(hexstr,dict): return None
    return int(hexstr,16)
def dec_str(hexstr):
    if not hexstr or hexstr=='0x' or isinstance(hexstr,dict): return None
    b=bytes.fromhex(hexstr[2:])
    if len(b)<64: 
        return b.rstrip(b'\x00').decode('utf-8','replace')
    off=int.from_bytes(b[0:32],'big'); ln=int.from_bytes(b[32:64],'big')
    return b[64:64+ln].decode('utf-8','replace')

EIP1967_IMPL=0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc
EIP1967_ADMIN=0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103
def impl_of(chain,addr):
    s=sload(chain,addr,EIP1967_IMPL)
    return dec_addr(s) if s and dec_uint(s) else None
def admin_of(chain,addr):
    s=sload(chain,addr,EIP1967_ADMIN)
    return dec_addr(s) if s and dec_uint(s) else None
