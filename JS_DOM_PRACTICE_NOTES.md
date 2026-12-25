# JS DOM 与表单练习（2026-12-25 自学）
## 核心
- querySelector / querySelectorAll 选元素；textContent 改文字；classList.toggle 切样式类
- addEventListener('click'/'submit') 绑事件；event.preventDefault() 阻止表单默认提交
- dataset 读 data-* 属性（作品集筛选已用）
- 表单校验：required + JS 检查空值/格式，错误提示写进页面，不用 alert
- localStorage 存草稿：setItem/getItem，刷新不丢；只存非敏感数据
- fetch + async/await 拿 JSON，try/catch 处理失败，失败给用户看得懂的提示
## 练习：留言表单校验器（纯JS逻辑，Node可测）
- validateName: 非空、2-20字
- validateEmail: 含@和.，无空格
- validateMessage: 5-500字
- 全部通过才允许提交
