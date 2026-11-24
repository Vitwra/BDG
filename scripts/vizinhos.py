import geopandas as gpd
import pyogrio

ARQ = "dados/brutos/MG_setores_CD2022.gpkg"
COD_JM = "3136207"   # João Monlevade (confirme no IBGE)

# 1) caixa em volta de João Monlevade (margem de ~0,4 grau, ~40 km)
jm = gpd.read_file(ARQ, where=f"CD_MUN = '{COD_JM}'", engine="pyogrio")
minx, miny, maxx, maxy = jm.total_bounds
m = 0.4
bbox = (minx - m, miny - m, maxx + m, maxy + m)

# 2) setores dessa região
reg = gpd.read_file(ARQ, bbox=bbox, engine="pyogrio",
                    columns=["CD_SETOR", "CD_MUN", "NM_MUN", "SITUACAO"])

# 3) contagem de setores por município
cont = reg.groupby(["CD_MUN", "NM_MUN"]).size().rename("setores")

# 4) municípios que fazem divisa com João Monlevade
mun = reg.dissolve(by=["CD_MUN", "NM_MUN"]).reset_index()
jm_geom = mun.loc[mun["CD_MUN"] == COD_JM, "geometry"].iloc[0]
viz = mun[mun.geometry.touches(jm_geom) | mun.geometry.intersects(jm_geom.buffer(0.0005))]
viz = viz[viz["CD_MUN"] != COD_JM]

print("Municipios que fazem divisa com Joao Monlevade:")
for _, r in viz.iterrows():
    print(f"  {r['CD_MUN']}  {r['NM_MUN']:<30} setores: {cont[(r['CD_MUN'], r['NM_MUN'])]}")
print(f"\nJoao Monlevade: {cont[(COD_JM, 'João Monlevade')] if (COD_JM, 'João Monlevade') in cont.index else 'ver arquivo'} setores")