"""
Gera sql/dados.sql a partir de dados/tratados/*.gpkg.
Uso: python scripts/gerar_dados_sql.py
"""
import geopandas as gpd
import pandas as pd
import shapely

SRID = 4674


def lit(v, kind):
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return "NULL"
    if kind == "int":
        return str(int(v))
    if kind == "num":
        return repr(float(v))
    if kind == "bool":
        return "TRUE" if bool(v) else "FALSE"
    s = str(int(v)) if isinstance(v, float) and float(v).is_integer() else str(v)
    return "'" + s.replace("'", "''") + "'"


def geom_lit(g):
    wkt = shapely.to_wkt(g, rounding_precision=8, trim=True)
    return f"ST_GeomFromEWKT('SRID={SRID};{wkt}')"


def inserir(f, tabela, df, colunas, com_geom=True):
    nomes = [c[1] for c in colunas] + (["geom"] if com_geom else [])
    cab = f"INSERT INTO {tabela} ({', '.join(nomes)}) VALUES "
    for i in range(len(df)):
        r = df.iloc[i]
        vals = [lit(r[c[0]], c[2]) for c in colunas]
        if com_geom:
            vals.append(geom_lit(df.geometry.iloc[i]))
        f.write(cab + "(" + ", ".join(vals) + ");\n")


setores = gpd.read_file("dados/tratados/setor_censitario.gpkg")
escolas = gpd.read_file("dados/tratados/escola.gpkg")
cursos = gpd.read_file("dados/tratados/curso_dagua.gpkg")

mun = (setores[["cd_mun", "nm_mun"]].drop_duplicates()
       .sort_values("cd_mun").reset_index(drop=True))
mun["uf"] = "MG"

with open("sql/dados.sql", "w", encoding="utf-8", newline="\n") as f:
    f.write("SET client_encoding = 'UTF8';\nBEGIN;\n\n")

    f.write("-- dependencia_administrativa\n")
    for cod, desc in [("PUBLICA", "Estabelecimento publico"),
                      ("PRIVADA", "Estabelecimento privado"),
                      ("NAO_INFORMADA", "Dependencia nao informada no OpenStreetMap")]:
        f.write(f"INSERT INTO dependencia_administrativa (codigo, descricao) "
                f"VALUES ({lit(cod,'txt')}, {lit(desc,'txt')});\n")

    f.write("\n-- municipio\n")
    inserir(f, "municipio", mun,
            [("cd_mun", "cod_ibge", "int"), ("nm_mun", "nome", "txt"), ("uf", "uf", "txt")],
            com_geom=False)

    f.write("\n-- setor_censitario\n")
    inserir(f, "setor_censitario", setores, [
        ("cd_setor", "cd_setor", "txt"), ("situacao", "situacao", "txt"),
        ("cd_sit", "cd_sit", "txt"), ("cd_tipo", "cd_tipo", "txt"),
        ("area_km2", "area_km2", "num"), ("cd_mun", "cd_mun", "int"),
        ("nm_dist", "nm_dist", "txt"), ("nm_subdist", "nm_subdist", "txt"),
        ("cd_bairro", "cd_bairro", "txt"), ("nm_bairro", "nm_bairro", "txt")])

    f.write("\n-- escola\n")
    inserir(f, "escola", escolas, [
        ("osm_id", "osm_id", "txt"), ("nome", "nome", "txt"),
        ("cod_inep", "cod_inep", "txt"), ("logradouro", "logradouro", "txt"),
        ("bairro", "bairro", "txt"), ("cod_ibge", "cod_ibge", "int"),
        ("cd_setor", "cd_setor", "txt"), ("dependencia", "dependencia", "txt"),
        ("dt_coleta", "dt_coleta", "txt")])

    f.write("\n-- curso_dagua\n")
    inserir(f, "curso_dagua", cursos, [
        ("osm_id", "osm_id", "txt"), ("nome", "nome", "txt"),
        ("tipo", "tipo", "txt"), ("intermitente", "intermitente", "bool"),
        ("extensao_km", "extensao_km", "num"), ("fonte", "fonte", "txt"),
        ("dt_coleta", "dt_coleta", "txt")])

    f.write("\nCOMMIT;\nANALYZE;\n")

print(f"municipios: {len(mun)} | setores: {len(setores)} | escolas: {len(escolas)} | rios: {len(cursos)}")
print("Gerado: sql/dados.sql")