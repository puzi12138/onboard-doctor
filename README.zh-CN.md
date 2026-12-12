# Onboard Doctor

[English](README.md) · **简体中文**

Onboard Doctor 是一款面向小型 Python 仓库的只读检查工具。第一次参与项目时，可以用它快速回答四个问题。

- 从哪里开始，文档讲清楚了吗？
- 在哪里能找到 Python 项目的元数据？
- 测试和持续集成（CI）从哪里启动？
- 文档中的本地链接是否有效？

`0.1` 版会检查仓库文档、Python 元数据、测试、GitHub Actions 工作流、Markdown 相对链接，以及文件名是否符合常见的敏感文件命名模式。检查过程不会安装依赖、运行项目代码、访问网络或修改被检查的仓库。

## 运行

```powershell
python -m pip install -e .
onboard-doctor .
onboard-doctor . --format markdown --output onboard-report.md
onboard-doctor . --format json --strict
```

没有错误时，命令返回 `0`。发现错误时返回 `1`。使用 `--strict` 时，警告也会使检查失败并返回 `1`。路径无效或命令行参数有误时返回 `2`。

## 检查项标识

通过 `--checks` 选择要运行的检查项。

```text
repository, docs, metadata, tests, ci, links, sensitive-files
```

例如，`onboard-doctor . --checks docs,links` 只检查面向贡献者的文档及其中的相对链接。

## GitHub Action

仓库中的 `action.yml` 定义了一个本地复合操作。其他仓库可以复制或引用本仓库，在检出代码后运行检查。

## 开发

```powershell
python -m pip install -e ".[test]"
python -m pytest
```

欢迎围绕具体问题提交 issue 或拉取请求。参与方式见 [CONTRIBUTING.md](CONTRIBUTING.md)。
