# `merge_version` 数据迁移操作说明

迁移器将 `01_7_16` 的 SQLite 学习数据迁入当前项目；资料上传、ChatDoc 远端文件和知识库任务仍由当前项目保留。迁移不会调用任何外部 API，所有模型凭据继续保留在本地环境变量中。

在项目根目录执行：

```powershell
New-Item -ItemType Directory -Force .migration-backups | Out-Null
Copy-Item ..\01_7_16\backend\learning_platform.db .migration-backups\source-before-merge.db
Push-Location backend
python -m migration.merge_version --source ..\.migration-backups\source-before-merge.db --target learning_platform.db --backup-dir ..\.migration-backups
python -m migration.merge_version --source ..\.migration-backups\source-before-merge.db --target learning_platform.db --apply --backup-dir ..\.migration-backups
Pop-Location
```

第一条迁移命令是试运行：它只在临时副本中执行。检查报告中的 `failures` 为空、`integrity.orphan_count` 为 `0` 且 `sqlite_integrity` 为 `ok` 后，再运行带 `--apply` 的正式导入命令。

正式导入前会自动备份已有目标数据库到 `.migration-backups/target-before-merge-*.db`。若完整性校验失败，停止服务后用最新目标备份覆盖 `backend/learning_platform.db`，再处理报告中的失败项。`.migration-backups/`、数据库、上传文件和报告均被 Git 忽略，不会推送到 GitHub。
