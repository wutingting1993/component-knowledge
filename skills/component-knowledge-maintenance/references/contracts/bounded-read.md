# 知识快照有界读取

`read_component_knowledge`、`read_component_interactions`、`read_knowledge_object_version` 和 `read_knowledge_draft` 支持可选 MCP 参数 `reviewRunId`。传入非空且最长 128 字符的字符串后启用有界模式。同一整理任务使用同一随机标识。原有身份、接口顺序、版本与草稿参数规则照常生效。省略该参数时沿用原有完整响应。HTTP POST 路径、请求和响应沿用原有契约。

有界响应包含 `snapshotId`（32 位十六进制字符串）、`artifactPath`（桥接进程私有临时目录中的绝对路径）。对象类型的响应还包含 `summary`，有界摘取版本、修订、草稿和状态字段。存在清单且响应预算允许时返回 `manifestCount`（非负整数）。摘要字段可能省略，核对完整基准时读取快照。落盘文件保存 `reviewRunId`、`tool`、实际 HTTP 请求参数 `arguments` 和完整返回 `data`。程序可直接读取这份数据进行比对，模型避免输出文件正文。重新连接 MCP 后需获取新快照。

`read_knowledge_snapshot` 是 MCP 本地工具。必填 `reviewRunId`、`snapshotId` 和 `section`。后者是字符串数组，逐层指定对象键或十进制数组下标。空数组指整个 `data`。可选 `offset` 为非负整数，默认 0。续读同一 section 时传入返回的位置。

请求示例 `{"reviewRunId":"review-27","snapshotId":"0123456789abcdef0123456789abcdef","section":["manifest","0"]}`。

响应示例 `{"jsonFragment":"null","nextOffset":null}`。

`jsonFragment` 是所选值的紧凑 JSON 字符串。`nextOffset` 是下次续读的字符位置（整数），读完时为 null。片段跨越字段或字符串时按原顺序连接再解码。单次成功 MCP result 的 UTF-8 JSON 编码上限为 4,000 字节，包含内容包装。无效标识、任务不匹配、路径不存在、下标或续读位置越界以 MCP `isError=true` 返回。服务读取失败仍沿用原业务错误。快照失效后重新读取，并核对版本或修订，按现有流程处理基准变化。

## 大产物校验与提交

组件知识快照额外返回 `submissionPath`（绝对路径）。完整计划输入过大时，把现有 `--check-plan` 生成的提交产物复制到该文件。批次中每个可提交组件使用自己的知识快照及产物位置，写入同一份已核对批次产物。工具在桥接进程的临时目录中定位文件，输入只接收任务标识和快照 ID。

- `validate_knowledge_artifact` 接收必填字符串 `reviewRunId`、`snapshotId`，校验脚本生成的完整产物摘要和原覆盖计划，成功返回字符串 `coverageDigest`、`reviewDigest` 和 `approvalToken`。令牌绑定同一完整产物摘要。请求示例 `{"reviewRunId":"review-27","snapshotId":"0123456789abcdef0123456789abcdef"}`。响应示例 `{"coverageDigest":"digest1","reviewDigest":"review1","approvalToken":"token1"}`。
- `submit_knowledge_artifact` 使用这两个参数，另需非空字符串 `componentId`、`coverageDigest`、`approvalToken`。请求示例 `{"reviewRunId":"review-27","snapshotId":"0123456789abcdef0123456789abcdef","componentId":"MetricsStrip","coverageDigest":"digest1","approvalToken":"token1"}`。工具从完整计划提取该组件的已校验请求，按基准选择首次或增量工具。原覆盖摘要、完整计划指纹、令牌及后端校验均适用。返回与有界读取相同的快照结构，示例 `{"snapshotId":"fedcba9876543210fedcba9876543210","artifactPath":"/private/path/result.json","summary":{"draftId":"D1"}}`。

产物缺失、身份不匹配、完整计划变化或审批失效时返回 MCP `isError=true`。访问计划文件要求桥接宿主支持打开常规文件时拒绝跟随符号链接。提交失败或响应不可用时先按组件查草稿状态，再判断是否重试。重新连接使旧快照不可用时，重新读取基准。此入口遵守原有用户审批和提交后回读步骤，且只创建草稿。
