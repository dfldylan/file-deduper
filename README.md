# file-deduper

一个小而清晰的跨平台文件去重工具。它扫描一个或多个“源目录”，检查文件是否已存在于一个或多个“目标目录”，输出 CSV/XLSX 报告，并可选择删除源目录中已确认的重复文件。

## 安装

```bash
python -m pip install -r requirements.txt
```

## 使用

```bash
python file_deduper.py \
  --source /path/to/source-a \
  --source /path/to/source-b \
  --target /path/to/target-a \
  --target /path/to/target-b \
  --report /path/to/report.csv
```

输出 `.xlsx` 报告时，将 `--report` 改为 `.xlsx` 文件名。

如需删除源目录中已确认重复的文件，请显式确认：

```bash
python file_deduper.py \
  --source /path/to/source \
  --target /path/to/target \
  --report /path/to/report.xlsx \
  --delete --yes
```
