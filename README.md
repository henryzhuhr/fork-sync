# Fork 同步

仅处理本人名下的公开 Fork，且上游必须公开。私有 Fork 由各仓库自行配置工作流。

每天北京时间 05:00 检查 henryzhuhr 的公开 Fork。手动运行默认只检查，可在 Actions 中查看汇总。未设置 FORK_SYNC_TOKEN 时始终只读。

将专用令牌保存为 Actions 密钥 FORK_SYNC_TOKEN。建议使用仅授权目标公开 Fork 的细粒度令牌，授予 Administration 和 Contents 读写权限，更新工作流文件还需要 Workflows 写权限。新增仓库需加入授权范围。经典 PAT 管理 Actions 需要 repo 权限，该权限也覆盖私有仓库，更新工作流可能还需要 workflow。

仅快进默认分支。跳过默认分支有独立提交、已归档、停用或列入 [例外名单](exclude.txt) 的仓库，保留其 Actions 设置。若在其他分支开发，请先将仓库加入名单，Actions 开关影响整个仓库。

每次正式运行都检查符合条件的 Fork，即使分支已一致也会关闭 Actions。若 Actions 已开启，先关闭并重新读取确认。读取失败、关闭失败或无法确认关闭时跳过该仓库，继续处理其他仓库。请检查运行摘要中的跳过原因，即使任务成功也可能存在权限不足的仓库。只读运行不会修改设置或分支。
