# MCP Probe para Obsidian (artefato simples)

Ferramenta simples para conectividade com MCP do Obsidian por:
- endpoint HTTP/SSE (`obsidian --transport sse`)
- processo local via `stdio` (`obsidian --transport stdio`)

## Estrutura
- `mcp_probe.py`: script principal
- `test_mcp_probe.py`: testes unitarios basicos
- `requirements.txt`: manifesto minimo
- `.env.example`: exemplo de variaveis para Obsidian MCP
- `run_obsidian_probe.ps1`: runner PowerShell para facilitar a execucao

## Como rodar os testes
```powershell
Push-Location "C:\Users\willian.goulart\Documents\DB1\PROJETOS\OMNI\omni-rodas\ia_first\mcp_probe"
python -m unittest -v
Pop-Location
```

## Uso rapido

### 1) Probe Obsidian via SSE
```powershell
Push-Location "C:\Users\willian.goulart\Documents\DB1\PROJETOS\OMNI\omni-rodas\ia_first\mcp_probe"
python .\mcp_probe.py obsidian --transport sse --url "http://127.0.0.1:3000/sse" --vault-path "C:\Users\seu.usuario\Documents\ObsidianVault"
Pop-Location
```

### 2) Probe Obsidian via stdio
```powershell
Push-Location "C:\Users\willian.goulart\Documents\DB1\PROJETOS\OMNI\omni-rodas\ia_first\mcp_probe"
python .\mcp_probe.py obsidian --transport stdio --command "npx -y <obsidian-mcp-server> --vault \"C:\Users\seu.usuario\Documents\ObsidianVault\"" --vault-path "C:\Users\seu.usuario\Documents\ObsidianVault" --startup-wait 2
Pop-Location
```

### 3) Runner com variaveis de ambiente
1. Copie `.env.example` e carregue variaveis no seu shell.
2. Execute:

```powershell
Push-Location "C:\Users\willian.goulart\Documents\DB1\PROJETOS\OMNI\omni-rodas\ia_first\mcp_probe"
.\run_obsidian_probe.ps1
Pop-Location
```

## Exemplo de output
```json
{
  "ok": true,
  "mode": "obsidian",
  "message": "Endpoint HTTP acessivel.",
  "details": {
    "url": "http://localhost:3000/sse",
    "status": 200,
    "content_type": "text/event-stream",
    "transport": "sse",
    "vault_path": "C:\\Users\\seu.usuario\\Documents\\ObsidianVault"
  }
}
```

