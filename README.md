# Fork 同步

仅处理本人名下的公开 Fork，且上游必须公开。私有 Fork 由各仓库自行配置工作流。

每天北京时间 08:17 检查 henryzhuhr 的公开 Fork。手动运行默认只检查，可在 Actions 中查看汇总。未设置 FORK_SYNC_TOKEN 时始终只读。

将一枚专用令牌保存为 Actions 密钥 FORK_SYNC_TOKEN。经典 PAT 的 public_repo 权限覆盖账号可写的所有公开仓库，包括非 Fork。涉及工作流文件变更还可能需要 workflow 权限。无需授予 repo 权限。若需进一步限制范围，可用仅授权指定公开 Fork 的细粒度令牌。

仅快进默认分支，跳过有独立提交、已归档、停用或列入 exclude.txt 的仓库。不会强推或执行被同步仓库中的脚本。更新分支可能触发目标仓库自身的 Actions。
