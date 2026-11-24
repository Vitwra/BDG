"""
Trata escolas e cursos d'agua do OSM para o recorte de 5 municipios.
Entradas : dados/brutos/osm_escolas.geojson, dados/brutos/osm_rios_*.geojson,
           dados/tratados/setor_censitario.gpkg
Saidas   : dados/tratados/escola.gpkg, dados/tratados/curso_dagua.gpkg
"""
import glob
from datetime import date

import geopandas as gpd
import pandas as pd
from shapely.geometry import MultiLineString
from shapely.validation import make_valid

SRID = 4674
SRID_METROS = 31983  # SIRGAS 2000 / UTM 23S, so para calcular comprimentos
COLETA = date.today().isoformat()  # ajuste se baixou em outra data

# --- municipios (dissolvidos a partir dos setores) ---
setores = gpd.read_file("dados/tratados/setor_censitario.gpkg")
mun = setores.dissolve(by="cd_mun").reset_index()[["cd_mun", "nm_mun", "geometry"]]
mun = mun.rename(columns={"cd_mun": "cod_ibge_mun"})


def osm_id(gdf):
    for c in ("@id", "id"):
        if c in gdf.columns:
            return gdf[c].astype(str)
    raise SystemExit(f"Nao achei coluna de id OSM. Colunas: {list(gdf.columns)}")


def col(gdf, nome):
    return gdf[nome] if nome in gdf.columns else pd.Series([None] * len(gdf), index=gdf.index)


# =================== ESCOLAS ===================
esc = gpd.read_file("dados/brutos/osm_escolas.geojson").to_crs(SRID)
n0 = len(esc)
esc["osm_id"] = osm_id(esc)
esc = esc.drop_duplicates("osm_id")
esc = gpd.sjoin(esc, mun, how="inner", predicate="within").drop(columns="index_right")
esc = esc.drop_duplicates("osm_id")
n_fora = n0 - len(esc)

# setor censitario de cada escola (ST_Within)
esc = gpd.sjoin(esc, setores[["cd_setor", "geometry"]], how="left", predicate="within").drop(columns="index_right")
esc = esc.drop_duplicates("osm_id")
n_sem_setor = int(esc["cd_setor"].isna().sum())

print("Valores de operator:type no OSM:", col(esc, "operator:type").value_counts(dropna=False).to_dict())
dep = col(esc, "operator:type").map({"public": "PUBLICA", "private": "PRIVADA"})
nome = col(esc, "name")
sem_nome = int(nome.isna().sum())

out_esc = gpd.GeoDataFrame({
    "osm_id": esc["osm_id"],
    "nome": nome.fillna("(sem nome)"),
    "cod_inep": col(esc, "ref:INEP"),
    "logradouro": col(esc, "addr:street"),
    "bairro": col(esc, "addr:suburb"),
    "cod_ibge": esc["cod_ibge_mun"].astype(int),
    "cd_setor": esc["cd_setor"],
    "dependencia": dep.fillna("NAO_INFORMADA"),
    "dt_coleta": COLETA,
}, geometry=esc.geometry.values, crs=SRID).rename_geometry("geom")
out_esc.to_file("dados/tratados/escola.gpkg", layer="escola", driver="GPKG")
print(f"[escolas] lidas: {n0} | descartadas (fora do recorte/duplicadas): {n_fora} | "
      f"sem nome: {sem_nome} | sem setor: {n_sem_setor} | finais: {len(out_esc)}")
print("          dependencia:", out_esc["dependencia"].value_counts().to_dict())

# =================== RIOS ===================
arqs = sorted(glob.glob("dados/brutos/osm_rios_*.geojson"))
print("Arquivos de rios:", [a.split("\\")[-1].split("/")[-1] for a in arqs])
partes = [gpd.read_file(a).to_crs(SRID) for a in arqs]
rios = pd.concat(partes, ignore_index=True)
rios = gpd.GeoDataFrame(rios, geometry="geometry", crs=SRID)
n_bruto = len(rios)
rios["osm_id"] = osm_id(rios)
rios = rios.drop_duplicates("osm_id")
n_unicos = len(rios)

# mantem so trechos que intersectam algum dos 5 municipios
uniao = mun.geometry.union_all()
rios = rios[rios.geometry.intersects(uniao)].copy()
n_recorte = len(rios)

rios["geometry"] = rios.geometry.apply(make_valid)
rios = rios[~rios.geometry.is_empty & rios.geometry.notna()]
rios["geometry"] = rios.geometry.apply(
    lambda g: g if g.geom_type == "MultiLineString" else MultiLineString(
        [g] if g.geom_type == "LineString" else
        [p for p in getattr(g, "geoms", []) if p.geom_type == "LineString"]))

wtype = col(rios, "waterway")
out_rio = gpd.GeoDataFrame({
    "osm_id": rios["osm_id"],
    "nome": col(rios, "name"),
    "tipo": wtype.map({"river": "RIO", "stream": "CORREGO"}).fillna("OUTRO"),
    "intermitente": col(rios, "intermittent").map({"yes": True, "no": False}),
    "extensao_km": (rios.to_crs(SRID_METROS).geometry.length / 1000).round(3),
    "fonte": "OSM",
    "dt_coleta": COLETA,
}, geometry=rios.geometry.values, crs=SRID).rename_geometry("geom")
out_rio.to_file("dados/tratados/curso_dagua.gpkg", layer="curso_dagua", driver="GPKG")

print(f"[rios] brutos: {n_bruto} | unicos (sem duplicados): {n_unicos} | "
      f"descartados fora do recorte: {n_unicos - n_recorte} | finais: {len(out_rio)}")
print(f"       sem nome: {int(out_rio['nome'].isna().sum())} | tipos: {out_rio['tipo'].value_counts().to_dict()}")

total = len(setores) + len(out_esc) + len(out_rio)
print(f"\nTOTAL de feicoes: setores {len(setores)} + escolas {len(out_esc)} + rios {len(out_rio)} = {total}")