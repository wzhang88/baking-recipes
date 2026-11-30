# 给维护者和 agent：新增配方并发布

仓库：`wzhang88/baking-recipes` · 网站：<https://wzhang88.github.io/baking-recipes/>

本仓库是静态 GitHub Pages 网站。**配方数据的唯一来源是 `recipes/*.json`**，`recipes/index.json` 控制首页顺序。不要只在聊天里总结配方，也不要把配方直接写进 `index.html`；提交到 `main` 并等 Pages 部署完成才算上线。

## 1. 先整理内容

- 从用户原始文字、照片和之后的更正确定版本。用户确认过的用量优先；看不清或未确认的材料、温度、步骤用 `certainty: "unconfirmed"` 和双语 `notes` 明说，不能猜成实测结果。
- 每份配方起一个小写、数字和连字符组成的稳定 ID，如 `purple-sweet-potato-ice-buns`。保存为 `recipes/purple-sweet-potato-ice-buns.json`，其中 `id` 必须相同。
- 参考相近的现有文件：面包看 `recipes/black-sesame-toast.json`，蛋糕看 `recipes/black-tea-chestnut-layer-cake.json`，换算规则看 `SCALING.md`。不要复制旧配方的错误数量、状态或试做记录。
- `title`、`summary`、`displayStatus`、section 标题、食材 `name`、`steps`、`notes`、照片 `alt` 和 `caption` 均提供 `zh` 与 `en`。确实缺少翻译时用 `null`，保留中文原文。
- `category` 取 `bread`、`cake` 或 `snack`；`status` 必须与网站现有筛选逻辑一致。参考已有配方来选，并用 `displayStatus` 准确区分已试做、待试做及待核。只有确认过的数值才加结构化 `quantity` 参与缩放；原始 `amount` 仍保留。

最小结构（具体字段和换算类型以相近现有配方为准）：

```json
{
  "id": "example-bread",
  "category": "bread",
  "status": "planned",
  "title": {"zh": "示例面包", "en": "Example Bread"},
  "summary": {"zh": "示例摘要", "en": "Example summary"},
  "sections": [
    {
      "title": {"zh": "面团", "en": "Dough"},
      "ingredients": [
        {
          "name": {"zh": "高筋面粉", "en": "Bread flour"},
          "amount": "100 g",
          "quantity": {"value": 100, "unit": "g"}
        }
      ]
    }
  ],
  "steps": [{"zh": "经确认的步骤。", "en": "A confirmed step."}],
  "notes": [],
  "photos": [],
  "trials": [],
  "displayStatus": {"zh": "待试做", "en": "To test"},
  "scale": {
    "type": "batch",
    "baseYield": {"count": 1, "unit": {"zh": "份原方", "en": "original batch"}},
    "multipliers": [0.5, 1, 2]
  }
}
```

示例只是字段演示，不要原样发布成真实配方。请核对 `status` 和 `displayStatus` 的含义；待试做配方可参照 `recipes/sea-salt-rolls.json` 的 `status`。

## 2. 加入索引和照片

1. 在 `recipes/index.json` 的 `ids` 数组里添加一次新 ID；顺序就是首页顺序。不要改变 `version: 1` 或删除旧 ID。
2. 如果有用户授权公开的照片，将原图放进 `assets/`，文件名用明确的英文小写名称。照片不要包含不愿公开的个人信息。
3. 在配方 JSON 中加入：

```json
"photos": [
  {
    "src": "assets/example-bread.jpeg",
    "alt": {"zh": "示例面包成品", "en": "Finished example bread"},
    "caption": {"zh": "本次成品", "en": "Finished bake"}
  }
]
```

`src` 是**从网站根目录**算起的路径，不是从 `recipes/` 算起。图片显示在展开后的配方正文中；首页卡片目前不以成品照作封面。

## 3. 验证文件和缓存版本

- 本地可运行 `python -m json.tool recipes/新ID.json` 和 `python -m json.tool recipes/index.json`；检查 ID 唯一、文件名一致、中英字段、所有照片路径确实存在。改了 JavaScript 时运行 `node --check app.js`。
- `app.js` 中分别以 `recipes/index.json?v=…` 和 ``recipes/${id}.json?v=…`` 加载数据。修改索引或配方后**提高相应 URL 的 `v` 数字**，避免浏览器继续使用旧 JSON；如果改了 `app.js`，同时提高 `index.html` 里 `app.js?v=…` 的数字。不要改变 JSON 文件内的 `version: 1`。
- 页面会 `Promise.all` 加载索引中的所有配方；一个 ID 拼错或 JSON 无效，可能让整个列表加载失败。发版前检查所有引用。

## 4. 通过 GitHub 网页提交

1. 打开仓库的 **Code** 页，在分支选择器中输入新名称，点 **Create branch … from main**。在工作分支操作，直到文件齐全。
2. 进入 `assets/`，点 **Add file → Upload files**，选择照片，填写 commit summary，提交到当前工作分支。
3. 进入 `recipes/`，用 **Add file → Upload files** 上传新配方 JSON 和更新后的 `index.json`。已有文件同名上传会替换其内容；核对路径和文件列表后提交。
4. 回到仓库根目录，以相同方式上传修改过的 `app.js`、`index.html`（如需缓存更新）。不要把它们上传到 `recipes/`。
5. 点分支页面的 **Compare & pull request**。在 **Files changed** 核对配方、索引、照片、缓存文件都在同一个 PR；确认目标是 `main`，再创建 PR 并合并。
6. 到 **Actions** 等待 `pages-build-deployment` 成功。打开网站，确认新增卡片出现、默认收起，展开后材料/步骤/照片可见，照片加载正常，中文/English 切换、搜索与换算正常。需要直接定位可用 `#配方ID` 的锚点。

若 GitHub 网页拒绝一次不完整的提交，先把文件补齐到工作分支再合并；不要让主站留下只含图片或只含索引的状态。网页提交失败时如改用 GitHub 插件，仍按相同文件顺序和完整性检查，并以 PR 合并到 `main`。

## 给另一个 agent 的交接语

> 请先读仓库根目录 `ADDING_RECIPES.md`、`recipes/README.md` 与 `SCALING.md`，再参考一份同类配方。把这次配方整理成中英双语 JSON，保留不确定项，将 ID 加入 `recipes/index.json`；有照片时上传到 `assets/` 并在 JSON 引用。通过 GitHub 网页在工作分支提交完整文件、建 PR 合并，等 Pages 部署成功，再检查线上卡片、照片、语言切换及换算。完成后给出线上链接和仍待确认的项目。
