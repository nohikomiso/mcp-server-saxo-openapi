# Maintainer guide

## Layout

| Path | Role |
|------|------|
| `src/mcp_server_saxo_openapi/server.py` | MCPServer / FastMCP compat (4 tools + pitfalls + realtime-market-data-gate resources) |
| `src/mcp_server_saxo_openapi/index.py` | `SaxoDocIndex` over `data/json` |
| `src/mcp_server_saxo_openapi/data/json/` | Bundled crawled spec (shipped in wheel) |

## Before every release

1. Sync spec from parent monorepo: `uv run python scripts/sync_saxo_agent_brain_spec.py`
2. Update `SPEC_FRESHNESS.md` and `__init__.py` snapshot constants.
3. Bump **all** version surfaces together:
   - `pyproject.toml` `[project].version`
   - `src/mcp_server_saxo_openapi/__init__.py` `__version__`
   - `CHANGELOG.md` latest heading
   - `SPEC_FRESHNESS.md` `package_version`
   - README / README.ja Version 行
4. Confirm `uv run saxo-doc-helper --version` matches before upload.
5. Run metadata gate: `uv run python -m unittest tests.test_release_metadata -v`

## Tests

```bash
cd tools/mcp-server-saxo-openapi
uv sync
uv run python -m unittest discover -s tests -v
uv build
```

`tests/test_mcp_entrypoint.py` covers MCP server import and stdio `initialize` + `tools/list`.

## Publish gate (TestPyPI first)

親 monorepo では Cursor スキル **`pypi-publish`**（`.cursor/skills/pypi-publish/SKILL.md`）とルール `70-pypi-publish.mdc` が正本。認証は `~/.pypirc` + `uvx twine`。

**wheel ビルド後（upload 前）— CLI と MCP エントリポイントの両方:**

```bash
# MCP エントリポイント（必須）
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"smoke","version":"0"}}}' \
  '{"jsonrpc":"2.0","method":"notifications/initialized"}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
| timeout 15 uvx --refresh --from ./dist/mcp_server_saxo_openapi-X.Y.Z-py3-none-any.whl mcp-server-saxo-openapi

# CLI（従来どおり）
uvx --refresh --from ./dist/mcp_server_saxo_openapi-X.Y.Z-py3-none-any.whl saxo-doc-helper --version
uvx --refresh --from ./dist/mcp_server_saxo_openapi-X.Y.Z-py3-none-any.whl saxo-doc-helper search-endpoints orders
```

GO checklist: MCP smoke が終了コード 0、`tools/list` に 4 ツール、`--version` が X.Y.Z、search non-empty、orders に CRITICAL WARNING。

### 1. TestPyPI

```bash
uvx twine upload --repository testpypi dist/*
```

### 2. Verify from TestPyPI

`--index-strategy unsafe-best-match` が必須（TestPyPI の新版 + PyPI 依存）。

```bash
uvx --refresh \
  --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ \
  --index-strategy unsafe-best-match \
  --from mcp-server-saxo-openapi==X.Y.Z saxo-doc-helper --version
uvx --refresh \
  --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ \
  --index-strategy unsafe-best-match \
  --from mcp-server-saxo-openapi==X.Y.Z saxo-doc-helper search-endpoints orders
```

GO checklist: `--version` が X.Y.Z、search non-empty、samples + CRITICAL WARNING on orders、schema/workflow tools work。**MCP エントリポイント smoke も同様に TestPyPI / 本番で実施:**

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"smoke","version":"0"}}}' \
  '{"jsonrpc":"2.0","method":"notifications/initialized"}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
| timeout 15 uvx --refresh \
  --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ \
  --index-strategy unsafe-best-match \
  --from mcp-server-saxo-openapi==X.Y.Z mcp-server-saxo-openapi
```

### 3. Production PyPI (GO only)

```bash
uvx twine upload dist/*
```

本番後は `uvx --refresh --from mcp-server-saxo-openapi==X.Y.Z saxo-doc-helper --version` と `uvx --refresh --from mcp-server-saxo-openapi==X.Y.Z mcp-server-saxo-openapi`（stdio smoke）で確認。

### 4. Public GitHub sync / tag / release

タグと GitHub Release は **公開リポ** [`nohikomiso/mcp-server-saxo-openapi`](https://github.com/nohikomiso/mcp-server-saxo-openapi) のみ。親 monorepo に `vX.Y.Z` を切らない。

**タグ push だけでは不十分。** 各版で GitHub **Release** を作成し、現行版には `--latest` を付ける。Release 本文は `CHANGELOG.md` の該当節を切り出す（親リポ [pypi-publish スキル](https://github.com/nohikomiso/saxso_option_trader/blob/master/.cursor/skills/pypi-publish/SKILL.md) のスニペット正本）。

```bash
# 親リポなど安全な cwd にいること
TMP=$(mktemp -d)
git clone https://github.com/nohikomiso/mcp-server-saxo-openapi.git "$TMP/mcp"
cd "$TMP/mcp"
rsync -a --delete \
  --exclude '.git/' \
  --exclude '.venv/' \
  --exclude 'dist/' \
  --exclude '__pycache__/' \
  --exclude '*.egg-info/' \
  /path/to/parent/tools/mcp-server-saxo-openapi/ \
  ./
# --delete で消えた公開専用ファイルを復元
git checkout HEAD -- .gitignore CONTRIBUTING.md 2>/dev/null || true
git add -u && git commit -m "release: vX.Y.Z …"
git tag -a vX.Y.Z -m "vX.Y.Z"
git push origin main && git push origin vX.Y.Z
# 必須: GitHub Release（CHANGELOG 節を notes に）
gh release create vX.Y.Z -R nohikomiso/mcp-server-saxo-openapi \
  --title "vX.Y.Z" --notes-file /tmp/notes-X.Y.Z.md --latest
cd /path/to/parent   # 必ず先に戻る
rm -rf "$TMP"
```

**必須**: `rsync --delete` 時は `--exclude '.git/'`。忘れると宛先 `.git` が消える。`$TMP` 削除前に `cd` で安全なパスへ戻る。

### 5. After publish (user)

Cursor MCP `saxo-openapi` を再起動し、必要なら `uvx --refresh` でキャッシュを更新する。
