"""
Recorta os setores censitários de João Monlevade a partir da malha de MG.
Entrada : dados/brutos/MG_setores_CD2022.gpkg
Saída   : dados/tratados/setor_censitario.gpkg  (EPSG:4674, MultiPolygon)
"""
import sys
import geopandas as gpd
import pyogrio
from shapely.geometry import MultiPolygon
from shapely.validation import make_valid

ENTRADA = "dados/brutos/MG_setores_CD2022.gpkg"
SAIDA = "dados/tratados/setor_censitario.gpkg"
CODS_MUN = ["3136207", "3106002", "3131703", "3155702", "3161908"]
NOME_MUN = "João Monlevade"
SRID = 4674                # SIRGAS 2000


def para_multipolygon(g):
    """Garante MultiPolygon, descartando partes que não sejam polígonos."""
    if g.geom_type == "MultiPolygon":
        return g
    if g.geom_type == "Polygon":
        return MultiPolygon([g])
    partes = [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon"]
    return MultiPolygon(partes) if partes else None


# 1) descobrir os nomes das colunas sem ler o arquivo inteiro
info = pyogrio.read_info(ENTRADA)
campos = list(info["fields"])
print("Colunas do arquivo:", campos)
print("CRS original:", info["crs"])

col_cod = next((c for c in campos if c.upper() == "CD_MUN"), None)
col_nome = next((c for c in campos if c.upper() == "NM_MUN"), None)

# 2) ler só os registros do município (filtro feito na leitura)
if col_cod:
    lista = ", ".join(f"'{c}'" for c in CODS_MUN)
    where = f"{col_cod} IN ({lista})"
elif col_nome:
    where = f"{col_nome} = '{NOME_MUN}'"
else:
    sys.exit("Não achei coluna de município. Me mande a lista de colunas impressa acima.")

gdf = gpd.read_file(ENTRADA, where=where, engine="pyogrio")
print(f"Setores lidos para o município: {len(gdf)}")
if len(gdf) == 0:
    sys.exit("Nenhum setor encontrado. Confira o código IBGE ou o nome do município.")

# 3) renomear a geometria PRIMEIRO, depois padronizar as demais colunas
gdf = gdf.rename_geometry("geom")
gdf.columns = [c if c == "geom" else c.lower() for c in gdf.columns]
gdf = gdf.set_geometry("geom")

# 4) reprojetar para 4674, se necessário
if gdf.crs is None or gdf.crs.to_epsg() != SRID:
    gdf = gdf.to_crs(SRID)

# 5) validar geometrias e forçar MultiPolygon
n_invalidas = int((~gdf.geometry.is_valid).sum())
gdf["geom"] = gdf.geometry.apply(make_valid).apply(para_multipolygon)
n_antes = len(gdf)
gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty].copy()
print(f"Geometrias inválidas corrigidas: {n_invalidas}")
print(f"Registros descartados (nulos/vazios): {n_antes - len(gdf)}")
print(f"Tipos geométricos finais: {list(gdf.geometry.geom_type.unique())}")

# 6) salvar
gdf.to_file(SAIDA, layer="setor_censitario", driver="GPKG")
print(f"Salvo: {SAIDA} com {len(gdf)} setores")