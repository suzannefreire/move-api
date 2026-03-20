# ==================== MOVE API - FastAPI Backend ====================
# API REST para a plataforma MOVE Business Management
# Deploy-ready: Railway / Render / Fly.io
# ====================================================================

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime, timedelta
import pandas as pd
import os

# ==================== APP ====================
app = FastAPI(title="MOVE API", description="MOVE Business Management API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção: ["https://seu-frontend.netlify.app"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

CONFIG = {
    "nome_empresa": "Chapa Quente",
    "tipo_negocio": "restauracao",
    "simbolo_moeda": "€",
    "unidades": [
        {"id": 1, "nome": "Coliseu", "ativa": True},
        {"id": 2, "nome": "Praça", "ativa": True},
    ],
    "metas": {
        "food_cost_max": 35,
        "labor_cost_max": 35,
        "prime_cost_max": 65,
        "margem_bruta_min": 60,
        "margem_liquida_min": 5,
    },
    "custos_fixos_mensais": {
        "aluguel": 3500, "energia": 800, "agua": 200,
        "internet": 80, "seguros": 300, "contabilidade": 250, "outros": 500,
    },
}

# ==================== MODELS ====================
class CompraItem(BaseModel):
    item: str
    quantidade: float
    unidade: str
    preco_unitario: float
    categoria: str

class CompraCreate(BaseModel):
    data: str
    loja: str
    fornecedor: str
    numero_fatura: str
    itens: List[CompraItem]
    taxa_iva: int = 23

class FornecedorCreate(BaseModel):
    nome: str
    contato: Optional[str] = None
    categoria: Optional[str] = None
    ativo: bool = True

# ==================== DATA ====================
def carregar_csv(nome: str) -> Optional[pd.DataFrame]:
    path = os.path.join(DATA_DIR, nome)
    try:
        return pd.read_csv(path) if os.path.exists(path) else None
    except Exception as e:
        print(f"Erro ao carregar {path}: {e}")
        return None

def salvar_csv(df: pd.DataFrame, nome: str) -> bool:
    path = os.path.join(DATA_DIR, nome)
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        df.to_csv(path, index=False)
        return True
    except Exception as e:
        print(f"Erro ao salvar {path}: {e}")
        return False

def calcular_kpis(loja="Todas", data_inicio=None, data_fim=None) -> Dict:
    df_vendas = carregar_csv("vendas_diarias.csv")
    df_compras = carregar_csv("compras_historico.csv")

    kpis = {
        "receita_total": 0, "total_pedidos": 0, "ticket_medio": 0,
        "food_cost": 0, "food_cost_pct": 0,
        "labor_cost": 0, "labor_cost_pct": 0,
        "prime_cost": 0, "prime_cost_pct": 0,
        "custos_fixos": sum(CONFIG["custos_fixos_mensais"].values()),
        "lucro_bruto": 0, "lucro_bruto_pct": 0,
        "lucro_liquido": 0, "lucro_liquido_pct": 0,
        "break_even": 0, "margem_seguranca": 0, "margem_seguranca_pct": 0,
    }

    if df_vendas is not None and len(df_vendas) > 0:
        df_v = df_vendas.copy()
        df_v["data"] = pd.to_datetime(df_v["data"])
        if data_inicio and data_fim:
            df_v = df_v[(df_v["data"] >= data_inicio) & (df_v["data"] <= data_fim)]
        if loja != "Todas" and "loja" in df_v.columns:
            df_v = df_v[df_v["loja"] == loja]
        kpis["receita_total"] = float(df_v["faturacao_bruta"].sum()) if "faturacao_bruta" in df_v.columns else 0
        kpis["total_pedidos"] = int(df_v["total_pedidos"].sum()) if "total_pedidos" in df_v.columns else 0
        kpis["ticket_medio"] = kpis["receita_total"] / kpis["total_pedidos"] if kpis["total_pedidos"] > 0 else 0

    if df_compras is not None and len(df_compras) > 0:
        df_c = df_compras.copy()
        if "data" in df_c.columns:
            df_c["data"] = pd.to_datetime(df_c["data"])
            if data_inicio and data_fim:
                df_c = df_c[(df_c["data"] >= data_inicio) & (df_c["data"] <= data_fim)]
        if loja != "Todas" and "loja" in df_c.columns:
            df_c = df_c[df_c["loja"] == loja]
        kpis["food_cost"] = float(df_c["valor_com_iva"].sum()) if "valor_com_iva" in df_c.columns else 0

    r = kpis["receita_total"]
    kpis["food_cost_pct"] = (kpis["food_cost"] / r * 100) if r > 0 else 0
    kpis["labor_cost"] = r * 0.30
    kpis["labor_cost_pct"] = 30.0
    kpis["prime_cost"] = kpis["food_cost"] + kpis["labor_cost"]
    kpis["prime_cost_pct"] = (kpis["prime_cost"] / r * 100) if r > 0 else 0
    kpis["lucro_bruto"] = r - kpis["food_cost"]
    kpis["lucro_bruto_pct"] = (kpis["lucro_bruto"] / r * 100) if r > 0 else 0
    kpis["lucro_liquido"] = r - kpis["prime_cost"] - kpis["custos_fixos"]
    kpis["lucro_liquido_pct"] = (kpis["lucro_liquido"] / r * 100) if r > 0 else 0
    mc = 1 - (kpis["food_cost_pct"] / 100) if kpis["food_cost_pct"] < 100 else 0.5
    kpis["break_even"] = (kpis["custos_fixos"] + kpis["labor_cost"]) / mc if mc > 0 else 0
    kpis["margem_seguranca"] = r - kpis["break_even"]
    kpis["margem_seguranca_pct"] = (kpis["margem_seguranca"] / r * 100) if r > 0 else 0
    return kpis

def gerar_alertas(kpis: Dict) -> List[Dict]:
    alertas = []
    m = CONFIG["metas"]
    if kpis["food_cost_pct"] > m["food_cost_max"]:
        alertas.append({"tipo": "danger", "icone": "fe-alert-triangle", "titulo": "Food Cost Alto",
            "mensagem": f"Food Cost em {kpis['food_cost_pct']:.1f}% (meta: <{m['food_cost_max']}%)",
            "acao": "Revisar preços de compra e porções"})
    if kpis["prime_cost_pct"] > m["prime_cost_max"]:
        alertas.append({"tipo": "danger", "icone": "fe-alert-circle", "titulo": "Prime Cost Crítico",
            "mensagem": f"Prime Cost em {kpis['prime_cost_pct']:.1f}% (meta: <{m['prime_cost_max']}%)",
            "acao": "Revisar food cost e labor cost urgentemente"})
    else:
        alertas.append({"tipo": "success", "icone": "fe-check-circle", "titulo": "Prime Cost OK",
            "mensagem": f"Prime Cost em {kpis['prime_cost_pct']:.1f}% dentro da meta", "acao": None})
    if kpis["margem_seguranca"] < 0:
        alertas.append({"tipo": "danger", "icone": "fe-trending-down", "titulo": "Abaixo do Break-Even",
            "mensagem": f"Faltam €{abs(kpis['margem_seguranca']):,.0f} para atingir o break-even",
            "acao": "Aumentar vendas ou reduzir custos urgentemente"})
    return alertas

# ==================== ENDPOINTS ====================

@app.get("/")
async def root():
    return {"message": "MOVE API v1.0 ✅", "docs": "/docs"}

@app.get("/api/health")
async def health():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}

@app.get("/api/company")
async def get_company():
    return {"success": True, "data": {k: CONFIG[k] for k in ["nome_empresa", "tipo_negocio", "simbolo_moeda"]}}

@app.get("/api/stores")
async def get_stores():
    return {"success": True, "data": CONFIG["unidades"]}

@app.get("/api/config")
async def get_config():
    return {"success": True, "data": {k: CONFIG[k] for k in ["nome_empresa", "tipo_negocio", "simbolo_moeda", "unidades", "metas"]}}

@app.get("/api/dashboard/kpis")
async def get_kpis(loja: str = Query("Todas"), data_inicio: Optional[str] = Query(None), data_fim: Optional[str] = Query(None)):
    return {"success": True, "data": calcular_kpis(loja, data_inicio, data_fim)}

@app.get("/api/dashboard/alertas")
async def get_alertas(loja: str = Query("Todas")):
    return {"success": True, "data": gerar_alertas(calcular_kpis(loja))}

@app.get("/api/dashboard/vendas-periodo")
async def get_vendas_periodo(loja: str = Query("Todas"), dias: int = Query(30)):
    df = carregar_csv("vendas_diarias.csv")
    if df is None or len(df) == 0:
        return {"success": True, "data": {"labels": [], "valores": []}}
    df["data"] = pd.to_datetime(df["data"])
    fim = df["data"].max()
    df = df[df["data"] >= fim - timedelta(days=dias)]
    if loja != "Todas" and "loja" in df.columns:
        df = df[df["loja"] == loja]
    g = df.groupby("data", as_index=False).agg({"faturacao_bruta": "sum"}).sort_values("data")
    return {"success": True, "data": {"labels": g["data"].dt.strftime("%d/%m").tolist(), "valores": g["faturacao_bruta"].tolist()}}

@app.get("/api/vendas")
async def get_vendas(loja: str = Query("Todas"), limit: int = Query(100)):
    df = carregar_csv("vendas_diarias.csv")
    if df is None: return {"success": True, "data": []}
    if loja != "Todas" and "loja" in df.columns: df = df[df["loja"] == loja]
    return {"success": True, "data": df.tail(limit).to_dict(orient="records")}

@app.get("/api/estoque")
async def get_estoque(loja: str = Query("Todas")):
    df = carregar_csv("estoque_consolidado.csv")
    if df is None: return {"success": True, "data": [], "resumo": {"total": 0, "criticos": 0, "atencao": 0}}
    if loja != "Todas" and "Loja" in df.columns: df = df[df["Loja"] == loja]
    criticos = int((df["Status"].str.upper() == "CRITICO").sum()) if "Status" in df.columns else 0
    atencao = int((df["Status"].str.upper().isin(["ATENCAO", "URGENTE"])).sum()) if "Status" in df.columns else 0
    return {"success": True, "data": df.to_dict(orient="records"), "resumo": {"total": len(df), "criticos": criticos, "atencao": atencao}}

@app.get("/api/cmv")
async def get_cmv(loja: str = Query("Todas"), categoria: str = Query("Todas")):
    df = carregar_csv("analise_cmv_precos_fase1.csv")
    if df is None: return {"success": True, "data": [], "resumo": {"total": 0, "margem_media": 0}}
    if categoria != "Todas" and "Categoria" in df.columns: df = df[df["Categoria"] == categoria]
    margem = 0
    if "Margem_Atual" in df.columns:
        try: margem = float(df["Margem_Atual"].str.replace("%", "").astype(float).mean())
        except: pass
    cats = df["Categoria"].unique().tolist() if "Categoria" in df.columns else []
    return {"success": True, "data": df.to_dict(orient="records"), "resumo": {"total": len(df), "margem_media": margem}, "categorias": cats}

@app.get("/api/dre")
async def get_dre(loja: str = Query("Todas")):
    df = carregar_csv("dre_hierarquico_janeiro_2025.csv")
    if df is None: return {"success": True, "data": []}
    if loja != "Todas" and "loja" in df.columns: df = df[df["loja"] == loja]
    return {"success": True, "data": df.to_dict(orient="records")}

@app.get("/api/compras")
async def get_compras(loja: str = Query("Todas")):
    df = carregar_csv("compras_historico.csv")
    if df is None: return {"success": True, "data": [], "resumo": {"total_gasto": 0, "num_faturas": 0}}
    if loja != "Todas" and "loja" in df.columns: df = df[df["loja"] == loja]
    total = float(df["valor_com_iva"].sum()) if "valor_com_iva" in df.columns else 0
    faturas = int(df["numero_fatura"].nunique()) if "numero_fatura" in df.columns else 0
    return {"success": True, "data": df.to_dict(orient="records"), "resumo": {"total_gasto": total, "num_faturas": faturas}}

@app.post("/api/compras")
async def criar_compra(compra: CompraCreate):
    df = carregar_csv("compras_historico.csv") or pd.DataFrame()
    linhas = []
    for item in compra.itens:
        val = item.quantidade * item.preco_unitario
        iva = val * compra.taxa_iva / 100
        linhas.append({"data": compra.data, "loja": compra.loja, "fornecedor": compra.fornecedor,
            "numero_fatura": compra.numero_fatura, "item": item.item, "categoria": item.categoria,
            "quantidade": item.quantidade, "unidade": item.unidade, "preco_unitario": item.preco_unitario,
            "valor_item": val, "taxa_iva": compra.taxa_iva, "valor_iva": iva, "valor_com_iva": val + iva})
    df = pd.concat([df, pd.DataFrame(linhas)], ignore_index=True)
    if salvar_csv(df, "compras_historico.csv"):
        return {"success": True, "message": f"{len(compra.itens)} itens registados"}
    raise HTTPException(status_code=500, detail="Erro ao salvar")

@app.get("/api/fornecedores")
async def get_fornecedores():
    df = carregar_csv("fornecedores.csv")
    if df is None: return {"success": True, "data": []}
    return {"success": True, "data": df.to_dict(orient="records")}

@app.post("/api/fornecedores")
async def criar_fornecedor(fornecedor: FornecedorCreate):
    df = carregar_csv("fornecedores.csv") or pd.DataFrame(columns=["nome", "contato", "categoria", "ativo"])
    df = pd.concat([df, pd.DataFrame([fornecedor.dict()])], ignore_index=True)
    if salvar_csv(df, "fornecedores.csv"):
        return {"success": True, "message": "Fornecedor cadastrado"}
    raise HTTPException(status_code=500, detail="Erro ao salvar")

# ==================== MAIN ====================
if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
