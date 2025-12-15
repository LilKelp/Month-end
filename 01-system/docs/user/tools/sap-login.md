# SAP Login
**類別**：ops
**版本**：v0.1 （更新日期：2025-12-15）

## 能力總覽
- 透過 SAP GUI Scripting（`win32com.client`）確保 SAP GUI 已登入。
- 支援以 `--print-json` 輸出結果（避免回傳敏感資訊）。

## 參數說明
- `--entry`：SAP Logon 連線項目名稱/描述。
- `--client`：SAP client（例如 `800`）。
- `--user`：SAP 使用者名稱。
- `--password`：SAP 密碼（不建議；優先使用 SSO 或外部設定檔）。
- `--config`：KEY=VALUE 設定檔路徑（請勿提交到 Git）。
- `--output-root`：輸出根目錄（建議 `03-outputs/sap-login/`）。
- `--timeout-s`：逾時秒數。
- `--no-start-saplogon`：不自動啟動 `saplogon.exe`。
- `--saplogon-path`：指定 `saplogon.exe` 路徑。
- `--print-json`：以 JSON 輸出結果。

## 常見用法（逐步）
1. 確認已安裝 SAP GUI 並啟用 Scripting。
2. 執行登入工具（避免在命令列提供密碼）。
3. 後續流程在同一台機器上接續 SAP GUI Session。

## 範例
- **快速範例**：`python 01-system/tools/ops/sap-login/sap_login.py --entry \"PRD\" --client 800 --user your_id --print-json`

## 輸入 / 輸出路徑
- 輸入來源：`02-inputs/...`（如需外部設定檔，請放在不提交的位置）
- 產出位置：`03-outputs/sap-login/...`

## 風險與權限
- 需要本機 Windows + SAP GUI + Scripting（COM）可用。
- 會操作 GUI 與可能啟動 SAP Logon；請在工作站環境執行。

## 故障排除
- 參考 `01-system/docs/agents/TROUBLESHOOTING.md`

## 版本與更新紀錄
- v0.1（2025-12-15）：匯入 `sap_login.py` 並完成基本註冊/文件。

