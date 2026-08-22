from rpc import *
from eth_hash_fallback import keccak
import json
MORPHO='0x42b18785ce0aed7bf7ca43a39471ed4c0a3e0bb5'
markets={m['id']:m for m in json.load(open('markets.json'))}
ids=list(markets)
m_nalpha=[i for i in ids if i.startswith('0x7a96549c')][0]
m_nopal=[i for i in ids if i.startswith('0xc867a94e')][0]
topicB='0x'+keccak(b'Borrow(bytes32,address,address,address,uint256,uint256)').hex()
def borrowers(mid, start):
    latest=88712000; step=9000000; who=set(); b=start
    while b<latest:
        e=min(b+step,latest)
        r=rpc('plume','eth_getLogs',[{'address':MORPHO,'topics':[topicB,mid],'fromBlock':hex(b),'toBlock':hex(e)}],tries=2)
        if isinstance(r,list):
            for lg in r: who.add('0x'+lg['topics'][2][-40:])
        else:
            # split into 3
            for bb in range(b,e,3000000):
                ee=min(bb+3000000,e)
                rr=rpc('plume','eth_getLogs',[{'address':MORPHO,'topics':[topicB,mid],'fromBlock':hex(bb),'toBlock':hex(ee)}],tries=2)
                if isinstance(rr,list):
                    for lg in rr: who.add('0x'+lg['topics'][2][-40:])
        b=e+1
    return who
def state(mid):
    ms=call_sig('plume',MORPHO,'market(bytes32)',mid[2:])
    return [int(ms[2+i*64:2+(i+1)*64],16) for i in range(6)]
def pos(mid,who):
    p=call_sig('plume',MORPHO,'position(bytes32,address)',mid[2:]+enc_addr(who))
    return int(p[2:66],16),int(p[66:130],16),int(p[130:194],16)
out=[]
for nm,mid,startblk in [('nALPHA',m_nalpha,6090000),('nOPAL',m_nopal,52200000)]:
    mk=markets[mid]; w=state(mid); tBA,tBS=w[2],w[3]
    price=dec_uint(call_sig('plume',mk['oracle'],'price()')); lltv=mk['lltv']
    who=borrowers(mid,startblk)
    tot_debt=tot_coll=tot_cv=unhealthy=insolvent=ndbt=0; worst=[]
    for a in who:
        ss,bs,coll=pos(mid,a)
        if bs==0 and coll==0: continue
        borrowed=bs*tBA//tBS if tBS else 0
        cv=coll*price//10**36
        tot_coll+=coll
        if borrowed>0:
            tot_debt+=borrowed; tot_cv+=cv; ndbt+=1
            if borrowed>cv*lltv//10**18: unhealthy+=1
            if borrowed>cv: insolvent+=1; worst.append((a,borrowed,cv))
    out.append(f"{nm} mkt {mid[:12]}: borrowers={len(who)} active={ndbt} mktBorrow={tBA/1e6:,.0f} sumDebt={tot_debt/1e6:,.0f} totColl={tot_coll/1e6:,.2f} collVal={tot_cv/1e6:,.0f} price={price/1e36:.4f} LLTV={lltv/1e16:.0f}% unhealthy={unhealthy} insolvent={insolvent}")
    for a,b,cv in worst[:8]: out.append(f"    INSOLVENT {a}: debt={b/1e6:,.0f} collVal={cv/1e6:,.0f}")
open('solvency_out.txt','w').write("\n".join(out))
print("\n".join(out))
print("DONE")
