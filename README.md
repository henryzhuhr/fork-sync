# Fork 同步

每天北京时间 08:17 检查 henryzhuhr 的公开 Fork。手动运行默认只检查，可在 Actions 中查看汇总。未设置 FORK_SYNC_TOKEN 时始终只读。

专用细粒度令牌需对目标仓库有 Contents 读写权限，涉及工作流更新还需 Workflows 读写权限。新增 Fork 需加入令牌授权范围。不要把令牌写入仓库。

仅快进默认分支，跳过有独立提交、已归档、停用或列入 exclude.txt 的仓库。不会强推或执行被同步仓库中的脚本。更新分支可能触发目标仓库自身的 Actions。
