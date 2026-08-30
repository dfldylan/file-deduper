# file-deduper

一个小而清晰的跨平台文件去重工具。它扫描一个或多个“源目录”，检查文件是否已存在于一个或多个“目标目录”，输出 CSV/XLSX 报告，并可选择删除源目录中已确认的重复文件。

判断流程：扩展名（不区分大小写）→ 文件大小 → SHA-256。只有内容哈希一致才算重复。默认只生成报告，不会修改任何文件。

## 安装

需要 Python 3.9 或更高版本。

```bash
python -m venv .venv
```

Windows：

```powershell
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pip install -e .
```

macOS / Linux：

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e .
```

## 卸载

如果按上面的方式安装到了虚拟环境，先激活该环境，再运行：

```bash
python -m pip uninstall file-deduper
```

之后可以删除项目中的 `.venv` 目录。Windows PowerShell：

```powershell
Remove-Item -Recurse -Force .venv
```

macOS / Linux：

```bash
rm -rf .venv
```

如果不再需要源码，也可以再删除整个 `file-deduper` 项目目录。卸载 Python 包不会自动删除你生成的报告文件或通过 `--cache` 创建的哈希缓存；这些文件请在确认无用后手动删除。

## 使用

先只生成报告：

```bash
file-deduper \
  --source "/path/to/source" \
  --destination "/path/to/destination" \
  --output file_compare.xlsx
```

Windows 示例：

```powershell
file-deduper --source "Z:\bak\.stversions\Documents" --destination "Z:\bak\Documents" --output file_compare.xlsx
```

确认报告无误后，才使用 `--delete`：

```bash
file-deduper -s "/path/to/source" -d "/path/to/destination" -o deleted.xlsx --delete
```

多个目录可以重复传参：

```bash
file-deduper -s source-a -s source-b -d archive-a -d archive-b
```

常用参数：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `-s, --source` | 必填 | 源目录，可多次使用 |
| `-d, --destination` | 必填 | 目标目录，可多次使用 |
| `-o, --output` | `file_compare.xlsx` | `.xlsx` 或 `.csv` 报告 |
| `--minimum-size` | `1024` | 忽略小于该字节数的文件 |
| `--ignore-extension` | `.ds_store` | 忽略扩展名，可多次使用 |
| `--workers` | 最多 4 | 哈希比较线程数 |
| `--cache` | 关闭 | JSON 哈希缓存文件路径 |
| `--ignore-file-extension` | 关闭 | 跨扩展名比较内容 |
| `--delete` | 关闭 | 删除源目录中确认重复的文件 |
| `--keep-empty-directories` | 关闭 | 删除后保留空目录 |

缓存示例：

```bash
file-deduper -s source -d archive --cache .file-deduper-cache.json
```

缓存只保存哈希；目录清单每次都会重新扫描。文件大小或修改时间变化后，对应缓存会自动失效。

## 安全设计

- 默认仅报告，不删除。
- 必须显式传入 `--delete` 才删除。
- 仅删除源目录中的文件；目标目录永不修改。
- 删除前用 SHA-256 确认内容一致。
- 删除模式拒绝源目录与目标目录相同、互相包含或嵌套。
- 只用 `rmdir` 清理真正为空的子目录，不递归强制删除目录。
- 被 `--ignore-extension` 忽略的文件不会被删除。如果目录中仍有这类文件，清理空目录时会安全地保留该目录，不会将它作为错误报告。
- 无法读取、扫描期间消失或无权限的文件不会被删除。

删除无法撤销，建议首次运行只查看报告，并保留备份。

## 报告字段

- `source`：源文件或目录的完整路径
- `item_type`：`file` 或 `directory`
- `size`：文件大小（字节）
- `extension`：扩展名
- `status`：文件为 `unique`、`duplicate`、`deleted` 或 `delete_failed`；目录为 `duplicate_contents`（纳入比较范围的文件均重复）、`contains_unique`、`no_files_in_scope` 或 `empty_directory_removed`
- `duplicate_of`：匹配到的目标文件路径
- `error`：删除失败时的错误信息

## 测试

测试只在系统临时目录中创建文件：

```bash
python -m unittest discover -s tests -v
```

## 作为 Python 模块调用

```python
from pathlib import Path
from file_deduper import CompareOptions, compare_folders
from file_deduper.reports import write_report

options = CompareOptions(
    minimum_size=1024,
    ignored_extensions={".ds_store"},
    workers=4,
    cache_path=Path(".file-deduper-cache.json"),
)
results = compare_folders(
    [Path("source")],
    [Path("archive")],
    options,
)
write_report(results, Path("file_compare.xlsx"))
```

## 项目结构

```text
file-deduper/
├── src/file_deduper/   # 扫描、索引、哈希、报告和命令行模块
├── tests/              # 安全场景与常见行为测试
├── README.md
├── requirements.txt
└── pyproject.toml
```
