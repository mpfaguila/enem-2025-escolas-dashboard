"""ENEM 2025 por Escola — Dashboard interativo Streamlit."""
from __future__ import annotations

import io
from pathlib import Path
from typing import Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ── page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ENEM 2025 por Escola",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── paths ─────────────────────────────────────────────────────────────────────
BASE     = Path(__file__).parent
PARQUET  = BASE / "data" / "final" / "enem_2025_escolas_consolidado.parquet"
CSV_PATH = BASE / "data" / "final" / "enem_2025_escolas_consolidado.csv"

# ── color scale (vermelho → laranja → amarelo → verde escuro) ─────────────────
COLOR_SCALE = [
    [0.0,  "#8B0000"],   # dark red
    [0.25, "#D2691E"],   # chocolate / orange
    [0.5,  "#DAA520"],   # goldenrod / dark yellow
    [0.75, "#9ACD32"],   # yellow-green
    [1.0,  "#006400"],   # dark green
]

METRIC_LABELS = {
    "media_geral":   "Média Geral",
    "media_lc":      "Linguagens (LC)",
    "media_ch":      "Ciências Humanas (CH)",
    "media_cn":      "Ciências da Natureza (CN)",
    "media_mt":      "Matemática (MT)",
    "media_redacao": "Redação (RD)",
}

# ── data loading ──────────────────────────────────────────────────────────────

@st.cache_data(show_spinner="Carregando base de dados …")
def load_data() -> Optional[pd.DataFrame]:
    if PARQUET.exists():
        try:
            return pd.read_parquet(PARQUET)
        except Exception:
            pass
    if CSV_PATH.exists():
        return pd.read_csv(CSV_PATH, low_memory=False)
    return None


def _to_str_sorted(series: pd.Series) -> list[str]:
    return sorted(series.dropna().unique().astype(str).tolist())


def _fmt(val) -> str:
    try:
        return f"{float(val):.2f}"
    except Exception:
        return str(val)


# ── sidebar filters ───────────────────────────────────────────────────────────

def apply_sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    with st.sidebar:
        st.image("https://www.gov.br/inep/pt-br/@@site-logo/INEP_Logo_Principal_CMYK.png/@@images/image", width=120)
        st.title("🔍 Filtros")
        st.caption("Todos os filtros afetam mapa e tabela simultaneamente.")

        # search by name
        search_name = st.text_input("🔎 Buscar escola pelo nome", "")

        st.divider()

        # geographic filters
        regiao_opts = ["Todas"] + _to_str_sorted(df["regiao"])
        regiao = st.multiselect("Região", options=regiao_opts[1:], default=[])

        if regiao:
            df_uf = df[df["regiao"].isin(regiao)]
        else:
            df_uf = df
        uf_opts = _to_str_sorted(df_uf["sg_uf"])
        uf = st.multiselect("UF", options=uf_opts, default=[])

        if uf:
            df_cid = df_uf[df_uf["sg_uf"].isin(uf)]
        else:
            df_cid = df_uf
        cidade_opts = _to_str_sorted(df_cid["no_municipio"])
        cidade = st.multiselect("Cidade", options=cidade_opts, default=[])

        meso_opts = _to_str_sorted(df_cid["mesorregiao"] if "mesorregiao" in df.columns else pd.Series(dtype=str))
        meso = st.multiselect("Mesorregião", options=meso_opts, default=[])

        micro_opts = _to_str_sorted(df_cid["microrregiao"] if "microrregiao" in df.columns else pd.Series(dtype=str))
        micro = st.multiselect("Microrregião", options=micro_opts, default=[])

        st.divider()

        # school type filters
        dep_opts = _to_str_sorted(df["dependencia_administrativa"] if "dependencia_administrativa" in df.columns else pd.Series(dtype=str))
        dep = st.multiselect("Dependência Administrativa", options=dep_opts, default=[])

        loc_opts = _to_str_sorted(df["localizacao"] if "localizacao" in df.columns else pd.Series(dtype=str))
        loc = st.multiselect("Localização", options=loc_opts, default=[])

        st.divider()

        # quantitative filters
        min_alunos = st.number_input("Qtd mínima de alunos", min_value=1, max_value=500, value=10, step=1)
        top_n = st.number_input("Top N escolas (0 = todas)", min_value=0, max_value=10000, value=0, step=10)

        st.divider()

        # metric / ordering
        metric = st.selectbox("Métrica de ordenação / cor do mapa", options=list(METRIC_LABELS.keys()),
                               format_func=lambda x: METRIC_LABELS[x])

        st.divider()
        only_coords = st.checkbox("Mostrar no mapa apenas escolas com coordenadas", value=True)
        show_no_coords_table = st.checkbox("Mostrar tabela de escolas sem coordenadas", value=False)

    # ── apply filters ─────────────────────────────────────────────────────────
    mask = pd.Series(True, index=df.index)

    if search_name.strip():
        mask &= df["no_escola"].str.contains(search_name.strip(), case=False, na=False)
    if regiao:
        mask &= df["regiao"].isin(regiao)
    if uf:
        mask &= df["sg_uf"].isin(uf)
    if cidade:
        mask &= df["no_municipio"].isin(cidade)
    if meso and "mesorregiao" in df.columns:
        mask &= df["mesorregiao"].isin(meso)
    if micro and "microrregiao" in df.columns:
        mask &= df["microrregiao"].isin(micro)
    if dep and "dependencia_administrativa" in df.columns:
        mask &= df["dependencia_administrativa"].isin(dep)
    if loc and "localizacao" in df.columns:
        mask &= df["localizacao"].isin(loc)

    mask &= df["qtd_alunos_validos"] >= min_alunos

    df_filtered = df[mask].copy()

    # top N
    if top_n > 0 and metric in df_filtered.columns:
        df_filtered = df_filtered.nlargest(top_n, metric)

    return df_filtered, metric, only_coords, show_no_coords_table


# ── KPI cards ─────────────────────────────────────────────────────────────────

def show_kpis(df: pd.DataFrame) -> None:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Escolas filtradas",           f"{len(df):,}")
    c2.metric("Alunos válidos",              f"{int(df['qtd_alunos_validos'].sum()):,}")
    c3.metric("Maior média geral",           _fmt(df["media_geral"].max()))
    c4.metric("Média geral (escolas filtradas)", _fmt(df["media_geral"].mean()))

    top_uf = (
        df.groupby("sg_uf")["qtd_alunos_validos"].count()
        .idxmax() if "sg_uf" in df.columns and df["sg_uf"].notna().any() else "—"
    )
    c5.metric("UF com mais escolas filtradas", str(top_uf))


# ── map ────────────────────────────────────────────────────────────────────────

def show_map(df: pd.DataFrame, metric: str, only_coords: bool) -> None:
    st.subheader("🗺️ Mapa das Escolas")

    col_map, col_opts = st.columns([4, 1])
    with col_opts:
        map_metric = st.selectbox(
            "Cor do mapa",
            options=list(METRIC_LABELS.keys()),
            format_func=lambda x: METRIC_LABELS[x],
            index=list(METRIC_LABELS.keys()).index(metric),
            key="map_metric_sel",
        )
        size_by = st.radio("Tamanho do ponto", ["Fixo", "Qtd alunos"], index=0)

    df_map = df.dropna(subset=["latitude", "longitude"]).copy()

    if df_map.empty:
        with col_map:
            st.info("Nenhuma escola com coordenadas nos filtros selecionados.")
        return

    hover_cols = {
        "no_escola":           True,
        "no_municipio":        True,
        "sg_uf":               True,
        "regiao":              True,
        "mesorregiao":         "mesorregiao" in df_map.columns,
        "microrregiao":        "microrregiao" in df_map.columns,
        "qtd_alunos_validos":  True,
        "media_geral":         True,
        "media_lc":            True,
        "media_ch":            True,
        "media_cn":            True,
        "media_mt":            True,
        "media_redacao":       True,
    }
    hover_data = {k: v for k, v in hover_cols.items() if v and k in df_map.columns}

    if size_by == "Qtd alunos":
        df_map["_size"] = (
            (df_map["qtd_alunos_validos"] - df_map["qtd_alunos_validos"].min())
            / (df_map["qtd_alunos_validos"].max() - df_map["qtd_alunos_validos"].min() + 1)
            * 18 + 4
        )
        size_col = "_size"
    else:
        size_col = None

    score_range = [
        float(df_map[map_metric].quantile(0.01)),
        float(df_map[map_metric].quantile(0.99)),
    ]

    fig = px.scatter_mapbox(
        df_map,
        lat="latitude",
        lon="longitude",
        color=map_metric,
        color_continuous_scale=COLOR_SCALE,
        range_color=score_range,
        size=size_col,
        size_max=20,
        hover_data=hover_data,
        labels=METRIC_LABELS,
        mapbox_style="carto-positron",
        zoom=3.4,
        center={"lat": -14.2, "lon": -51.9},
        opacity=0.85,
        height=540,
    )
    fig.update_layout(
        margin={"r": 0, "t": 0, "l": 0, "b": 0},
        coloraxis_colorbar=dict(
            title=METRIC_LABELS.get(map_metric, map_metric),
            thickness=14,
        ),
    )

    with col_map:
        st.plotly_chart(fig, use_container_width=True)

    st.caption(
        f"📍 {len(df_map):,} escolas com coordenadas exibidas. "
        f"{len(df) - len(df_map):,} sem coordenadas (não plotadas)."
    )


# ── table ─────────────────────────────────────────────────────────────────────

def show_table(df: pd.DataFrame, show_no_coords: bool) -> None:
    st.subheader("📋 Tabela de Escolas")

    display_cols = [
        "ranking_brasil_media_geral", "no_escola", "no_municipio", "sg_uf",
        "regiao", "qtd_alunos_validos",
        "media_geral", "media_lc", "media_ch", "media_cn", "media_mt", "media_redacao",
        "dependencia_administrativa", "localizacao",
    ]
    available = [c for c in display_cols if c in df.columns]

    df_show = df[available].sort_values("ranking_brasil_media_geral", na_position="last")

    col_cfg = {
        "ranking_brasil_media_geral": st.column_config.NumberColumn("Rank BR", format="%d"),
        "no_escola":                  st.column_config.TextColumn("Escola"),
        "no_municipio":               st.column_config.TextColumn("Município"),
        "sg_uf":                      st.column_config.TextColumn("UF"),
        "regiao":                     st.column_config.TextColumn("Região"),
        "qtd_alunos_validos":         st.column_config.NumberColumn("Alunos", format="%d"),
        "media_geral":                st.column_config.NumberColumn("Média Geral", format="%.2f"),
        "media_lc":                   st.column_config.NumberColumn("LC", format="%.2f"),
        "media_ch":                   st.column_config.NumberColumn("CH", format="%.2f"),
        "media_cn":                   st.column_config.NumberColumn("CN", format="%.2f"),
        "media_mt":                   st.column_config.NumberColumn("MT", format="%.2f"),
        "media_redacao":              st.column_config.NumberColumn("Redação", format="%.2f"),
        "dependencia_administrativa": st.column_config.TextColumn("Dependência"),
        "localizacao":                st.column_config.TextColumn("Localização"),
    }

    st.dataframe(df_show, column_config=col_cfg, use_container_width=True, hide_index=True)

    # download buttons
    dc1, dc2, _ = st.columns([1, 1, 4])
    csv_bytes = df_show.to_csv(index=False).encode("utf-8-sig")
    dc1.download_button(
        "⬇️ Download CSV",
        data=csv_bytes,
        file_name="enem_2025_escolas_filtrado.csv",
        mime="text/csv",
    )
    try:
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            df_show.to_excel(writer, index=False, sheet_name="ENEM 2025 por Escola")
        buf.seek(0)
        dc2.download_button(
            "⬇️ Download Excel",
            data=buf.getvalue(),
            file_name="enem_2025_escolas_filtrado.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    except ImportError:
        dc2.caption("(openpyxl não instalado — Excel indisponível)")

    # optional: schools without coordinates
    if show_no_coords and "latitude" in df.columns:
        df_no_coord = df[df[["latitude", "longitude"]].isna().any(axis=1)]
        if not df_no_coord.empty:
            st.divider()
            st.subheader(f"📍 Escolas sem coordenadas ({len(df_no_coord):,})")
            st.dataframe(
                df_no_coord[available].sort_values("ranking_brasil_media_geral", na_position="last"),
                column_config=col_cfg,
                use_container_width=True,
                hide_index=True,
            )


# ── charts ────────────────────────────────────────────────────────────────────

def show_charts(df: pd.DataFrame, metric: str) -> None:
    st.subheader("📊 Análise Exploratória")

    tab1, tab2, tab3, tab4 = st.tabs([
        "Histograma", "Boxplot por UF", "Top N escolas", "Distribuição de alunos"
    ])

    with tab1:
        fig = px.histogram(
            df, x="media_geral",
            nbins=60,
            title="Distribuição da Média Geral das Escolas Filtradas",
            labels={"media_geral": "Média Geral"},
            color_discrete_sequence=["#2196F3"],
        )
        fig.update_layout(yaxis_title="Nº de Escolas", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        if "sg_uf" in df.columns and df["sg_uf"].notna().any():
            # order by median
            order = (
                df.groupby("sg_uf")["media_geral"]
                .median()
                .sort_values(ascending=False)
                .index.tolist()
            )
            fig = px.box(
                df, x="sg_uf", y="media_geral",
                category_orders={"sg_uf": order},
                title="Distribuição da Média Geral por UF",
                labels={"sg_uf": "UF", "media_geral": "Média Geral"},
                color_discrete_sequence=["#4CAF50"],
            )
            fig.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Dados de UF não disponíveis.")

    with tab3:
        n_top = st.slider("Nº de escolas no ranking", 10, 100, 20, step=5)
        if metric in df.columns:
            df_top = df.nlargest(n_top, metric)[["no_escola", "sg_uf", metric, "qtd_alunos_validos"]].copy()
            df_top["label"] = df_top["no_escola"].str[:40] + " (" + df_top["sg_uf"].fillna("") + ")"
            fig = px.bar(
                df_top.sort_values(metric),
                x=metric, y="label",
                orientation="h",
                title=f"Top {n_top} Escolas — {METRIC_LABELS.get(metric, metric)}",
                labels={metric: METRIC_LABELS.get(metric, metric), "label": ""},
                color=metric,
                color_continuous_scale=COLOR_SCALE,
                height=max(400, n_top * 22),
            )
            fig.update_layout(showlegend=False, yaxis={"tickfont": {"size": 10}})
            st.plotly_chart(fig, use_container_width=True)

    with tab4:
        fig = px.histogram(
            df, x="qtd_alunos_validos",
            nbins=80,
            title="Distribuição da Quantidade de Alunos por Escola",
            labels={"qtd_alunos_validos": "Qtd Alunos Válidos"},
            color_discrete_sequence=["#FF9800"],
            log_y=True,
        )
        fig.update_layout(yaxis_title="Nº de Escolas (escala log)", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    st.title("🎓 ENEM 2025 por Escola — Mapa Interativo")
    st.caption(
        "Dashboard exploratório com base nos Microdados do ENEM 2025 (INEP), "
        "Censo Escolar 2025 e API de Localidades IBGE."
    )

    df = load_data()

    if df is None:
        st.error("Base consolidada não encontrada.")
        st.info(
            """
Para gerar a base, execute o pipeline a partir da raiz do projeto:

```bash
# Instalar dependências
pip install -r requirements.txt

# Rodar pipeline completo (faz download + processamento + consolidação)
python main.py
```

Após a conclusão, recarregue esta página.
"""
        )
        return

    st.success(f"Base carregada: **{len(df):,}** escolas | **{int(df['qtd_alunos_validos'].sum()):,}** alunos válidos")

    df_filtered, metric, only_coords, show_no_coords_table = apply_sidebar_filters(df)

    if df_filtered.empty:
        st.warning("Nenhuma escola encontrada com os filtros selecionados. Ajuste os filtros.")
        return

    show_kpis(df_filtered)
    st.divider()
    show_map(df_filtered, metric, only_coords)
    st.divider()
    show_table(df_filtered, show_no_coords_table)
    st.divider()
    show_charts(df_filtered, metric)

    st.divider()
    st.caption(
        "⚠️ **Aviso metodológico:** Os resultados refletem apenas participantes válidos "
        "associados às escolas nos microdados ENEM 2025. Médias são influenciadas por "
        "seleção de alunos, perfil socioeconômico, quantidade de participantes e "
        "disponibilidade de dados cadastrais. Use como ferramenta exploratória, "
        "não como avaliação definitiva da qualidade da escola."
    )


if __name__ == "__main__":
    main()
