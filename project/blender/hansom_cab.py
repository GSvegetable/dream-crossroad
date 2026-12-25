"""hansom_cab.py —— 1888 伦敦 Hansom 双轮出租马车（生成器）。

依赖：numpy + scipy（scipy 只用 Delaunay 做轮廓三角化）。

用法：python3 hansom_cab.py 输出.glb
节点：Body / WheelL / WheelR（车轮原点=轮轴，绕 Z 转）

坐标约定（与仓库其它 Blender 脚本不同，注意）：
  · 单位米，**Y 轴向上**（glTF 标准），**+X 是车头（马的方向）**
  · **原点在车轮正下方的地面**：轮轴高 0.70 m，轮半径 0.70 m
  · 贴地摆放时不用再抬

注：对话里给的模型文件 hansom_v2.glb 比这个脚本多两个节点（DoorL / DoorR，
左右对开车门），说明模型来自这个脚本的更新版本；脚本按现状保留，门在
后续版本里补。
"""

import numpy as np, json, struct, sys
from scipy.spatial import Delaunay
import numpy as np, json, struct, sys
from scipy.spatial import Delaunay

MATS = {'lacquer':([.012,.012,.014,1],0,.16),'maroon':([.17,.012,.012,1],0,.25),'iron':([.04,.038,.036,1],.9,.45),
        'brass':([.78,.55,.22,1],1,.28),'leather':([.085,.03,.018,1],0,.55),'glass':([.75,.82,.80,.28],0,.05),
        'wood':([.19,.09,.035,1],0,.5)}
AXLE = np.array([-.05,.70,0.])

def unit(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)

def mesh(mat, V, F):
    """按 40° 折角拆分顶点后算法线"""
    V=np.asarray(V,float); F=np.asarray(F)
    fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); ok=np.linalg.norm(fn,axis=1)>1e-12; F,fn=F[ok],fn[ok]; u=unit(fn)
    inc={}
    for i,f in enumerate(F):
        for v in f: inc.setdefault(tuple(np.round(V[v],6)),[]).append(i)
    nv,nn,nf=[],[],[]
    for i,f in enumerate(F):
        for v in f:
            ids=inc[tuple(np.round(V[v],6))]; keep=[j for j in ids if u[i]@u[j]>.766]
            nv.append(V[v]); nn.append(unit(fn[keep].sum(0))); nf.append(len(nf))
    return (mat,np.array(nv),np.array(nn),np.array(nf).reshape(-1,3))

def spline(p,n=8,closed=False):
    p=np.asarray(p,float); q=np.vstack([p[-1],p,p[:2]]) if closed else np.vstack([p[0],p,p[-1]]); out=[]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1:i+3]
        for t in np.linspace(0,1,n,endpoint=False):
            out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    if not closed: out.append(p[-1])
    return np.array(out)

def rings(mat,P,caps=True):
    """P[段, 周向, 3]"""
    nv,nu,_=P.shape; V=P.reshape(-1,3); idx=np.arange(nv*nu).reshape(nv,nu); idx=np.hstack([idx,idx[:,:1]])
    a,b,c,d=idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]
    F=np.concatenate([np.stack([a,b,c],-1).reshape(-1,3),np.stack([a,c,d],-1).reshape(-1,3)])
    if caps:
        c0,c1=len(V),len(V)+1; V=np.vstack([V,P[0].mean(0),P[-1].mean(0)])
        e=[]
        for k in range(nu):
            j=(k+1)%nu; e+=[[c0,j,k],[c1,(nv-1)*nu+k,(nv-1)*nu+j]]
        F=np.vstack([F,e])
    vol=np.einsum('ij,ij->i',V[F[:,0]],np.cross(V[F[:,1]],V[F[:,2]])).sum()
    return mesh(mat,V,F if vol>0 else F[:,::-1])

def tube(mat,pts,r,seg=12,smooth=True,flat=1.0,taper=1.0):
    """沿任意路径扫掠椭圆截面；flat=次轴比例，taper=末端半径比例"""
    path=spline(pts,8) if smooth else np.asarray(pts,float)
    T=unit(np.gradient(path,axis=0)); up=np.array([0,0,1.]) if abs(T[0,2])<.9 else np.array([1.,0,0])
    N=unit(np.cross(up,T[0])); P=[]
    a=np.linspace(0,2*np.pi,seg,endpoint=False); s=np.linspace(1,taper,len(path))
    for p,t,k in zip(path,T,s):
        N=unit(N-t*(N@t)); B=np.cross(t,N)
        P.append(p+r*k*(np.cos(a)[:,None]*N+flat*np.sin(a)[:,None]*B))
    return rings(mat,np.array(P))

def lathe(mat,profile,center,axis='y',seg=64,rot=0):
    """profile = 闭合或两端在轴上的 (半径, 轴向) 列表"""
    p=np.asarray(profile,float); t=np.linspace(0,2*np.pi,seg,endpoint=False)+rot
    c,s=p[:,:1]*np.cos(t),p[:,:1]*np.sin(t); h=np.repeat(p[:,1:],seg,1)
    P=np.stack([c,h,s] if axis=='y' else [c,s,h],-1)+center
    return rings(mat,P,caps=False)

def prism(mat,outline,z0,z1,hole=None,step=.02):
    """XY 平面轮廓沿 Z 挤出，可带一个窗洞"""
    def dense(q):
        q=np.asarray(q,float); out=[]
        for a,b in zip(q,np.roll(q,-1,0)):
            n=max(1,int(np.ceil(np.linalg.norm(b-a)/step))); out+=list(a+(b-a)*np.linspace(0,1,n,endpoint=False)[:,None])
        return np.array(out)
    def area(q): return (q[:,0]*np.roll(q[:,1],-1)-np.roll(q[:,0],-1)*q[:,1]).sum()/2
    def inside(pt,q):
        a,b=q,np.roll(q,-1,0); m=(a[:,1]>pt[1])!=(b[:,1]>pt[1])
        x=a[m,0]+(pt[1]-a[m,1])*(b[m,0]-a[m,0])/(b[m,1]-a[m,1]); return (x>pt[0]).sum()%2==1
    loops=[dense(outline)]
    if area(loops[0])<0: loops[0]=loops[0][::-1]
    if hole is not None:
        h=dense(hole); loops.append(h if area(h)<0 else h[::-1])
    pts=np.vstack(loops); n=len(pts); V=np.vstack([np.c_[pts,np.full(n,z0)],np.c_[pts,np.full(n,z1)]]); F=[]
    for tri in Delaunay(pts).simplices:
        c=pts[tri].mean(0)
        if not inside(c,loops[0]) or (hole is not None and inside(c,loops[1])): continue
        a,b,d=pts[tri]
        if (b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0])<0: tri=tri[::-1]
        F.append(tri+n); F.append(tri[::-1])
    o=0
    for l in loops:
        m=len(l)
        for k in range(m):
            i,j=o+k,o+(k+1)%m; F+=[[i,j,j+n],[i,j+n,i+n]]
        o+=m
    return mesh(mat,V,F)

def sheet(mat,curve,z0,z1,th=.022):
    """XY 曲线加厚成板（车顶、后壁、挡泥板）"""
    c=spline(curve,10); t=unit(np.gradient(c,axis=0)); n=np.c_[-t[:,1],t[:,0]]
    return prism(mat,np.vstack([c+n*th/2,(c-n*th/2)[::-1]]),z0,z1,step=.2)

def V3(x,y,z): return np.array([x,y,z],float)

# ---------------- 车身
B=[]
side=np.vstack([spline([(-.30,.45),(-.48,.56),(-.57,.82),(-.60,1.20),(-.58,1.62),(-.53,1.90)],8),
                spline([(-.53,1.90),(-.42,1.99),(0,2.03),(.45,1.99)],8),[(.44,1.93),(.37,1.90)],
                spline([(.37,1.90),(.34,1.55),(.37,1.30),(.52,1.17),(.72,1.10)],8),
                spline([(.72,1.10),(.80,.95),(.76,.70),(.64,.50),(.50,.45)],8)])
win=spline([(-.36,1.40),(-.10,1.37),(.18,1.40),(.22,1.60),(.18,1.80),(-.10,1.84),(-.36,1.78),(-.40,1.60)],6,True)
for z in (-.52,.52):
    s=np.sign(z); f=z+s*.022
    B+=[prism('lacquer',side,z-.018,z+.018,win),prism('glass',win,z-.003,z+.003)]
    B.append(tube('brass',np.c_[side,np.full(len(side),f)].tolist()+[[*side[0],f]],.006,8,False))
    B.append(tube('brass',np.c_[win,np.full(len(win),f)].tolist()+[[*win[0],f]],.008,8,False))
    # 下部饰板与红色描线
    pan=spline([(-.44,.70),(-.48,1.00),(-.46,1.22),(0,1.24),(.28,1.18),(.56,.98),(.62,.74),(.48,.58),(0,.55),(-.30,.58)],6,True)
    B.append(prism('maroon',pan,*sorted([z+s*.016,z+s*.023])))
    B.append(tube('brass',np.c_[pan,np.full(len(pan),z+s*.025)].tolist()+[[*pan[0],z+s*.025]],.004,8,False))
B.append(sheet('lacquer',[(-.30,.45),(-.48,.56),(-.57,.82),(-.60,1.20),(-.58,1.62),(-.53,1.90),(-.42,1.99),(0,2.03),(.48,1.99)],-.52,.52))
B.append(sheet('lacquer',[(-.30,.45),(.10,.43),(.50,.45),(.64,.50),(.76,.70),(.80,.95),(.72,1.11),(.66,1.16)],-.52,.52))
# 对开半截门
for z0,z1 in ((-.50,-.008),(.008,.50)):
    d=[(.60,.62),(.66,.60),(.64,1.34),(.58,1.36)]
    B.append(prism('lacquer',d,z0,z1))
    loop=[(.668,y,z) for y,z in ((.70,z0+.05),(.70,z1-.05),(1.24,z1-.05),(1.24,z0+.05),(.70,z0+.05))]
    B.append(tube('brass',loop,.006,8,False))
    B.append(lathe('brass',[(0,0),(.012,.004),(.018,.02),(.012,.034),(0,.038)],V3(.655,1.20,z1-.06 if z0<0 else z0+.06),seg=24))
# 座椅：软包长座与竖条靠背
B.append(tube('leather',[(-.28,.90,-.47),(-.28,.90,.47)],.085,32,False,2.1))
B.append(prism('wood',[(-.30,.47),(.02,.47),(.02,.84),(-.52,.84),(-.47,.62)],-.50,.50))
for z in np.linspace(-.43,.43,9):
    B.append(tube('leather',[(-.50,.97,z),(-.52,1.20,z),(-.52,1.46,z)],.052,16,True,1.12))
    B.append(lathe('brass',[(0,-.006),(.009,0),(0,.006)],V3(-.465,1.22,z+.05 if z<.4 else z),seg=12))
B.append(tube('leather',[(-.51,1.47,-.47),(-.51,1.47,.47)],.062,32,False))
# 车顶后部车夫座
B.append(prism('wood',[(-.92,1.66),(-.60,1.66),(-.60,1.71),(-.92,1.71)],-.30,.30))
B.append(tube('leather',[(-.77,1.75,-.27),(-.77,1.75,.27)],.045,24,False,2.8))
B.append(tube('iron',[(-.92,1.72,-.29),(-.96,1.95,-.29),(-.95,2.00,0),(-.96,1.95,.29),(-.92,1.72,.29)],.014))
B.append(prism('wood',[(-1.02,1.18),(-.74,1.14),(-.74,1.17),(-1.02,1.21)],-.28,.28))
for z in (-.26,.26):
    B+=[tube('iron',[(-.56,1.30,z),(-.78,1.45,z),(-.80,1.66,z)],.016),tube('iron',[(-.55,.82,z),(-.82,.95,z),(-.90,1.16,z)],.016),
        tube('iron',[(-1.0,1.20,z),(-.98,1.45,z),(-.90,1.66,z)],.012)]
# 车顶缰绳架、后踏步
B.append(tube('brass',[(.30,2.01,-.34),(.32,2.10,-.30),(.32,2.11,0),(.32,2.10,.30),(.30,2.01,.34)],.010))
B.append(tube('iron',[(-.45,.55,.30),(-.75,.38,.34),(-.92,.36,.34)],.014))
B.append(prism('iron',[(-1.02,.34),(-.82,.34),(-.82,.36),(-1.02,.36)],.24,.44))
# 车灯
for s in (-1,1):
    c=V3(.46,1.34,s*.63)
    B.append(lathe('glass',[(.058,-.075),(.082,.075)],c,seg=4,rot=np.pi/4))
    B.append(lathe('brass',[(0,.07),(.094,.075),(.092,.09),(.045,.12),(.022,.125),(.022,.16),(.034,.165),(0,.19)],c,seg=32))
    B.append(lathe('brass',[(0,-.13),(.016,-.12),(.022,-.10),(.064,-.085),(.064,-.074),(0,-.072)],c,seg=32))
    for k in range(4):
        a=np.pi/4+k*np.pi/2; d=V3(np.cos(a),0,np.sin(a))
        B.append(tube('brass',[c+d*.058+[0,-.075,0],c+d*.082+[0,.075,0]],.006,8,False))
    B.append(lathe('wood',[(0,-.07),(.012,-.07),(.012,0),(0,.004)],c,seg=16))
    B.append(tube('iron',[(.38,1.22,s*.54),(.44,1.20,s*.62),(.46,1.23,s*.63)],.010))
# 车辕、挡架、下沉车轴、板簧
for s in (-1,1):
    B.append(tube('wood',[(-.45,.62,s*.50),(.20,.66,s*.57),(.85,.82,s*.55),(1.60,1.02,s*.42),(2.45,1.08,s*.37)],.036,16,True,.8,.62))
    B.append(tube('brass',[(2.43,1.08,s*.371),(2.52,1.083,s*.369)],.026,16,False))
    B.append(tube('iron',[(AXLE[0],AXLE[1],s*.90),(AXLE[0],AXLE[1],s*.64),(AXLE[0],.56,s*.60),(AXLE[0],.34,s*.46),(AXLE[0],.33,0)],.027,16,False))
    for k in range(5):
        h=.48-.07*k
        B.append(tube('iron',[(-.05-h,.60-k*.016,s*.60),(-.05,.51-k*.016,s*.60),(-.05+h,.60-k*.016,s*.60)],.026,10,True,.28))
    for x in (-.53,.43): B.append(tube('iron',[(x,.60,s*.60),(x,.64,s*.52)],.016,10,False))
    B.append(tube('iron',[(-.05,.45,s*.60),(-.05,.36,s*.48)],.018,10,False))
    B.append(tube('iron',[(.62,.55,s*.40),(.90,.34,s*.52),(1.02,.34,s*.54)],.012))
    B.append(prism('iron',[(.96,.31),(1.14,.31),(1.14,.33),(.96,.33)],*sorted([s*.48,s*.62])))
B.append(tube('wood',[(.90,.83,-.55),(.90,.83,.55)],.026,12,False))

# ---------------- 车轮（局部坐标：原点在轮心，轴向 Z）
def wheel(s):
    W=[]; o=V3(0,0,0)
    ring=lambda m,r0,r1,w,seg=128: lathe(m,[(r0,-w+.006),(r0+.006,-w),(r1-.006,-w),(r1,-w+.006),(r1,w-.006),(r1-.006,w),(r0+.006,w),(r0,w-.006),(r0,-w+.006)],o,'z',seg)
    W+=[ring('iron',.674,.700,.030),ring('maroon',.615,.674,.026)]
    W.append(lathe('maroon',[(0,-.085),(.055,-.085),(.072,-.070),(.085,-.035),(.090,0),(.085,.035),(.060,.060),(.052,.10),(0,.10)],o,'z'))
    for z in (-.062,.055,.092): W.append(lathe('brass',[(.050,z-.009),(.079 if z<.08 else .060,z-.006),(.079 if z<.08 else .060,z+.006),(.050,z+.009)],o,'z'))
    W.append(lathe('brass',[(0,.10),(.038,.10),(.040,.125),(.026,.14),(0,.145)],o,'z',8))
    for k in range(14):
        a=2*np.pi*k/14; d=V3(np.cos(a),np.sin(a),0)
        W.append(tube('maroon',[d*r for r in np.linspace(.075,.625,9)],.027,16,False,.65,.68))
        W.append(lathe('iron',[(0,-.004),(.007,0),(0,.004)],d*.645+[0,0,.028],'z',10))
    if s<0: W=[(m,v*[1,1,-1],n*[1,1,-1],f[:,::-1]) for m,v,n,f in W]
    return W

NODES=[('Body',B,[0,0,0]),('WheelL',wheel(-1),[AXLE[0],AXLE[1],-.76]),('WheelR',wheel(1),[AXLE[0],AXLE[1],.76])]

def write_glb(path):
    g={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0,1,2]}],"nodes":[],"meshes":[],"materials":[],"accessors":[],"bufferViews":[]}
    blob=bytearray(); names=list(MATS)
    for n in names:
        c,m,r=MATS[n]; d={"name":n,"pbrMetallicRoughness":{"baseColorFactor":c,"metallicFactor":m,"roughnessFactor":r}}
        if c[3]<1: d.update(alphaMode="BLEND",doubleSided=True)
        g["materials"].append(d)
    def acc(a,ct,ty,tg,bounds=False):
        g["bufferViews"].append({"buffer":0,"byteOffset":len(blob),"byteLength":a.nbytes,"target":tg}); blob.extend(a.tobytes())
        x={"bufferView":len(g["bufferViews"])-1,"componentType":ct,"count":a.size if ty=="SCALAR" else len(a),"type":ty}
        if bounds: x["min"],x["max"]=a.min(0).tolist(),a.max(0).tolist()
        g["accessors"].append(x); return len(g["accessors"])-1
    for i,(name,parts,pos) in enumerate(NODES):
        prims=[]
        for k,m in enumerate(names):
            V,N,F,n=[],[],[],0
            for mat,v,nn,f in parts:
                if mat==m: V.append(v);N.append(nn);F.append(f+n);n+=len(v)
            if not V: continue
            p=acc(np.vstack(V).astype('<f4'),5126,"VEC3",34962,True); q=acc(np.vstack(N).astype('<f4'),5126,"VEC3",34962)
            r=acc(np.vstack(F).astype('<u4'),5125,"SCALAR",34963)
            prims.append({"attributes":{"POSITION":p,"NORMAL":q},"indices":r,"material":k})
        g["meshes"].append({"name":name,"primitives":prims}); g["nodes"].append({"name":name,"mesh":i,"translation":[float(x) for x in pos]})
    g["buffers"]=[{"byteLength":len(blob)}]
    j=json.dumps(g).encode(); j+=b' '*(-len(j)%4)
    with open(path,'wb') as fh:
        fh.write(struct.pack('<III',0x46546C67,2,28+len(j)+len(blob)))
        fh.write(struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(blob),0x004E4942)+bytes(blob))
    print(sum(len(f) for _,ps,_ in NODES for *_,f in ps),'tris')

if __name__=='__main__': write_glb(sys.argv[1] if len(sys.argv)>1 else 'hansom.glb')
