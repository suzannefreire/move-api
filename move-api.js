// frontend/move-api.js
// =====================================================
// Substitua MOVE_API_URL pela URL que o Railway/Render
// gerar após o deploy (ex: https://move-api.up.railway.app)
// =====================================================

const MOVE_API_URL = "https://SEU-PROJETO.up.railway.app"; // ← alterar após deploy

const MOVE_API = {
  baseUrl: MOVE_API_URL,

  async _get(endpoint) {
    const res = await fetch(`${this.baseUrl}${endpoint}`);
    if (!res.ok) throw new Error(`Erro ${res.status}: ${endpoint}`);
    return await res.json();
  },

  async _post(endpoint, body) {
    const res = await fetch(`${this.baseUrl}${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error(`Erro ${res.status}: ${endpoint}`);
    return await res.json();
  },

  // Config
  async getCompany()   { return this._get("/api/company"); },
  async getStores()    { return this._get("/api/stores"); },
  async getConfig()    { return this._get("/api/config"); },

  // Dashboard
  async getKPIs(loja = "Todas", dataInicio = null, dataFim = null) {
    let url = `/api/dashboard/kpis?loja=${encodeURIComponent(loja)}`;
    if (dataInicio) url += `&data_inicio=${dataInicio}`;
    if (dataFim)    url += `&data_fim=${dataFim}`;
    return this._get(url);
  },
  async getAlertas(loja = "Todas") {
    return this._get(`/api/dashboard/alertas?loja=${encodeURIComponent(loja)}`);
  },
  async getVendasPeriodo(loja = "Todas", dias = 30) {
    return this._get(`/api/dashboard/vendas-periodo?loja=${encodeURIComponent(loja)}&dias=${dias}`);
  },

  // Módulos
  async getVendas(loja = "Todas", limit = 100) {
    return this._get(`/api/vendas?loja=${encodeURIComponent(loja)}&limit=${limit}`);
  },
  async getEstoque(loja = "Todas") {
    return this._get(`/api/estoque?loja=${encodeURIComponent(loja)}`);
  },
  async getCMV(loja = "Todas", categoria = "Todas") {
    return this._get(`/api/cmv?loja=${encodeURIComponent(loja)}&categoria=${encodeURIComponent(categoria)}`);
  },
  async getDRE(loja = "Todas") {
    return this._get(`/api/dre?loja=${encodeURIComponent(loja)}`);
  },
  async getCompras(loja = "Todas") {
    return this._get(`/api/compras?loja=${encodeURIComponent(loja)}`);
  },
  async criarCompra(compra)         { return this._post("/api/compras", compra); },
  async getFornecedores()            { return this._get("/api/fornecedores"); },
  async criarFornecedor(fornecedor)  { return this._post("/api/fornecedores", fornecedor); },

  // Health
  async health() { return this._get("/api/health"); },
};
