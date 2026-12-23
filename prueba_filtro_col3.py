# Uso: python prueba_filtro_col3.py (desde la raíz del repositorio)
# Aplica a los datos de Col.2 el filtro de frecuencia de Col.3 (>=70% de años en veg. natural -> moda del grupo; empate: la más tardía)
import numpy as np, pandas as pd, fuegocausal as fc
exec(open('prep_col2.py').read())
L0=fc.matriz_lulc(df)
NAT=np.array([3,59,60,67,66,12,63]); col={3:0,59:0,60:0,67:1,66:2,12:3,63:4}; rep=[3,67,66,12,63]
idxm=np.full(L0.shape,-1,np.int8)
for c,j in col.items(): idxm[L0==c]=j
nat=idxm>=0; valid=~np.isin(L0,[0,27])
ap=nat.sum(1)>=0.7*valid.sum(1)
cnt=np.stack([(idxm==j).sum(1) for j in range(5)],1)
last=np.stack([np.where((idxm==j).any(1), idxm.shape[1]-1-np.argmax((idxm==j)[:,::-1],axis=1), -1) for j in range(5)],1)
moda=(cnt*100+last).argmax(1)
L1=L0.copy(); m=nat&ap[:,None]; L1[m]=np.broadcast_to(np.array(rep)[moda][:,None],L0.shape)[m]
print('píxeles donde aplica',ap.mean().round(3),'| píxeles con algún año cambiado de grupo',((fc.grupo_de(L1.ravel())!=fc.grupo_de(L0.ravel())).reshape(L0.shape).any(1)).mean().round(3))
COH=range(2014,2022)
pares,_=fc.panel_apilado(df,cohortes=COH,verbose=False)
A=set(fc.RESULTADOS[list(fc.RESULTADOS)[0]]); D=fc.RESULTADOS['Degradación a matorral/pastizal']
dfB=df.copy(); dfB[fc.COLS_LULC]=L1
def rep_(nom,d,p):
    for on,o in [('antrópico',A),('degradación',D)]:
        dif=fc.diferencias_por_tratado(d,p,o); b=dif[dif.grupo=='Bosque']
        r=fc.att_promedio_post(b,1,3,n_boot=200).iloc[0]; e=fc.att_event_study(b,n_boot=100).set_index('k')
        print(f"{nom} | bosque -> {on}: k1-3 {100*r.ATT:.2f} ({100*r.IC_inf:.2f},{100*r.IC_sup:.2f}) k2 {100*e.ATT[2]:.2f} k7 {100*e.ATT[7]:.2f} n {r.n_trat}")
rep_('Original',df,pares)
rep_('Filtro, mismos pares',dfB,pares)
p2,_=fc.panel_apilado(dfB,cohortes=COH,verbose=False); rep_('Filtro, reemparejado',dfB,p2)
for nom,d,p in [('Original',df,pares),('Filtro reemp.',dfB,p2)]:
    r=fc.att_promedio_post(fc.diferencias_por_tratado(d,p,A),1,3,n_boot=200).iloc[0]; print(nom,'todas antrópico',round(100*r.ATT,2),round(100*r.IC_inf,2),round(100*r.IC_sup,2))
