/* C 语言课程包（谭浩强《C程序设计》第五版 章节对应）
 * 知识点按教材目录组织，讲解与题目为原创，不是书中原文。
 * 加载后自动注册进 TeachEngine，教学流程里就能选到这些章节。
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(require("./engine.js"));
  else root.CCourse = factory(root.TeachEngine);
})(typeof self !== "undefined" ? self : this, function (E) {
  "use strict";

  function kp(id, text, kw) { return { id: id, text: text, kw: kw }; }

  /* ---------------- 10 章知识点 ---------------- */

  var TOPICS = [
    {
      id: "c-intro", audience: "college", course: "C 语言", title: "程序与 C 语言", grade: "第1章",
      summary: "C 是编译型语言：源程序要经过编译、连接才能变成可执行文件；程序从 main 开始执行。",
      lesson: {
        intro: "这一章回答一个问题：你写的 .c 文件，是怎么变成能双击运行的程序的？",
        diagram: '<svg viewBox="0 0 320 96" xmlns="http://www.w3.org/2000/svg" font-family="-apple-system,PingFang SC,sans-serif"><rect x="6" y="30" width="66" height="36" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="39" y="53" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">源文件.c</text><text x="78" y="53" font-size="13" fill="#7c8ba2" text-anchor="middle" font-weight="400">→</text><rect x="88" y="30" width="60" height="36" rx="8" fill="#f3f7fc" stroke="#dfe8f2"/><text x="118" y="53" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">目标.obj</text><text x="154" y="53" font-size="13" fill="#7c8ba2" text-anchor="middle" font-weight="400">→</text><rect x="164" y="30" width="64" height="36" rx="8" fill="#e7f8ef" stroke="#35a86c"/><text x="196" y="53" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">可执行</text><text x="234" y="53" font-size="13" fill="#7c8ba2" text-anchor="middle" font-weight="400">→</text><rect x="244" y="30" width="66" height="36" rx="8" fill="#fff4e5" stroke="#ef8d43"/><text x="277" y="53" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">运行</text><text x="160" y="20" font-size="10" fill="#7c8ba2" text-anchor="middle" font-weight="400">编译型：四步走完才能跑</text></svg>',
        points: [
          { t: "① 编译型语言，不是解释执行", d: "C 代码要先整体翻译成机器指令再运行，所以改一行就要重新编译。像 Python 那样边读边跑的，叫解释执行。" },
          { t: "② 四步：编辑 → 编译 → 连接 → 运行", d: "编辑写源码(.c)；编译生成目标文件(.obj/.o)；连接把目标文件和库拼成可执行文件(.exe)；最后运行。", code: "gcc hello.c -o hello   # 编译+连接一步完成" },
          { t: "③ 程序从 main 开始", d: "一个 C 程序可以有多个函数，但必须有且只有一个 main，执行永远从 main 的第一条语句开始。" },
          { t: "④ 语句以分号结束", d: "漏分号是最常见的编译错误；另外 C 严格区分大小写，Main 和 main 不是一回事。" }
        ],
        example: { code: "#include <stdio.h>\nint main(){\n  printf(\"Hello\\n\");\n  return 0;\n}", out: "Hello", d: "#include 是预处理命令，main 是入口，return 0 表示正常结束。" },
        pitfalls: ["把分号写成中文「；」，编译器直接报错", "以为保存就能运行，忘了编译"],
        check: [
          { q: "C 程序从哪个函数开始执行？", options: ["main", "printf", "#include", "第一个定义的函数"], answer: "A", why: "main 是唯一入口。" },
          { q: "C 源文件保存后可以直接运行，不需要编译。", answer: "错", why: "C 是编译型语言，必须先编译连接。" }
        ]
      },

      keypoints: [
        kp("k1", "源程序要经过编译和连接才能运行", ["编译", "连接", "可执行", "目标程序"]),
        kp("k2", "C 程序由函数组成，必须有 main 函数", ["main", "函数", "主函数"]),
        kp("k3", "语句以分号结束，C 区分大小写", ["分号", "区分大小写", "大小写"])
      ],
      traps: [{ pattern: "解释执行|逐行解释|不需要编译", desc: "C 是编译型语言，不是解释执行。" }],
      rebuttal: {
        claim: "C 源程序要先编译、再连接，才能生成可执行文件。",
        challenge: "保存成 .c 文件双击就能跑吧？还要编译这么麻烦？",
        hint: "编译把源码变成目标文件，连接才把它变成可执行程序。"
      },
      transfer: {
        retell: { prompt: "用自己的话说：一段 C 代码从写完到能运行，中间经历了什么？", kw: ["编译", "连接", "可执行"] },
        judge: { prompt: "C 程序从 main 函数开始执行。", answer: true, why: "main 是程序的入口。" },
        solve: { stem: "C 源文件的扩展名是：", options: [".cpp", ".c", ".obj", ".exe"], answer: "B", why: "C 源文件用 .c，.obj 是目标文件，.exe 是可执行文件。" }
      },
      links: { CONCEPT_CONFUSION: ["c-data"] }
    },
    {
      id: "c-algo", audience: "college", course: "C 语言", title: "算法", grade: "第2章",
      summary: "算法有五个特性：有穷性、确定性、可行性、输入、输出；三种基本结构是顺序、选择、循环。",
      lesson: {
        intro: "写程序之前，先要想清楚「怎么做」——这一步就是算法。",
        diagram: '<svg viewBox="0 0 320 96" xmlns="http://www.w3.org/2000/svg" font-family="-apple-system,PingFang SC,sans-serif"><rect x="8" y="26" width="92" height="40" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="54" y="50" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">顺序</text><text x="54" y="66" font-size="9" fill="#7c8ba2" text-anchor="middle" font-weight="400">一条接一条</text><polygon points="160,22 206,46 160,70 114,46" fill="#fff4e5" stroke="#ef8d43"/><text x="160" y="50" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">选择</text><rect x="222" y="26" width="90" height="40" rx="8" fill="#e7f8ef" stroke="#35a86c"/><text x="267" y="50" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">循环</text><text x="267" y="66" font-size="9" fill="#7c8ba2" text-anchor="middle" font-weight="400">重复执行</text><text x="160" y="18" font-size="10" fill="#7c8ba2" text-anchor="middle" font-weight="400">三种基本结构</text></svg>',
        points: [
          { t: "① 算法的五个特性", d: "有穷性（有限步内结束）、确定性（每步无歧义）、可行性（能执行）、有零个或多个输入、有一个或多个输出。" },
          { t: "② 可以没有输入，但必须有输出", d: "比如「输出 1+2 的结果」，没有任何输入，但一定得输出点什么，否则算法没有意义。" },
          { t: "③ 三种基本结构", d: "顺序（一条接一条）、选择（if）、循环（while/for）。任何复杂算法都能用这三种结构组合出来，这就是结构化程序设计。" },
          { t: "④ 描述工具", d: "自然语言、流程图（菱形=判断，矩形=处理，平行四边形=输入输出）、N-S 图、伪代码。" }
        ],
        example: { code: "输入三个数，输出最大值：\n先让 max=a；\n如果 b>max 则 max=b；\n如果 c>max 则 max=c；\n输出 max。", out: "最大值", d: "这是「顺序 + 选择」的组合，没有用到循环。" },
        pitfalls: ["把「算法必须有输入」当成特性", "以为流程图只能表示顺序结构"],
        check: [
          { q: "下列不属于算法特性的是：", options: ["有穷性", "确定性", "可行性", "无限性"], answer: "D", why: "算法必须在有限步内结束。" },
          { q: "一个算法可以没有输入。", answer: "对", why: "可以没有输入，但必须有输出。" }
        ]
      },

      keypoints: [
        kp("k1", "算法必须有穷、确定、可行", ["有穷", "确定", "可行"]),
        kp("k2", "算法可以没有输入，但必须有输出", ["输入", "输出"]),
        kp("k3", "三种基本结构：顺序、选择、循环", ["顺序", "选择", "循环"])
      ],
      traps: [{ pattern: "算法必须有输入|一定要有输入", desc: "算法可以没有输入（比如直接输出常数），但必须有输出。" }],
      rebuttal: {
        claim: "算法可以没有输入，但不能没有输出。",
        challenge: "没有输入，它拿什么算？输入总得有一个吧？",
        hint: "比如「输出 1+2 的结果」，不需要任何输入。"
      },
      transfer: {
        retell: { prompt: "说说算法和程序的区别，以及算法的三个必要特性。", kw: ["有穷", "确定", "可行", "步骤"] },
        judge: { prompt: "一个算法可以没有输入。", answer: true, why: "可以没有输入，但必须有输出。" },
        solve: { stem: "下列不属于算法特性的是：", options: ["有穷性", "确定性", "可行性", "无限性"], answer: "D", why: "算法必须有穷。" }
      },
      links: { CONCEPT_CONFUSION: ["c-loop"] }
    },
    {
      id: "c-data", audience: "college", course: "C 语言", title: "数据类型与运算符", grade: "第3章",
      summary: "基本类型有 int、char、float、double；两个整数相除会截断取整；++ 分前置和后置。",
      lesson: {
        intro: "C 对类型特别较真：5/2 到底是 2 还是 2.5，全看两边的类型。",
        diagram: '<svg viewBox="0 0 320 96" xmlns="http://www.w3.org/2000/svg" font-family="-apple-system,PingFang SC,sans-serif"><rect x="10" y="22" width="140" height="34" rx="8" fill="#fdecea" stroke="#e2574c"/><text x="80" y="44" font-size="12" fill="#a1362c" text-anchor="middle" font-weight="400">5 / 2  =  2</text><text x="160" y="44" font-size="10" fill="#7c8ba2" text-anchor="middle" font-weight="400">整数除法截断</text><rect x="10" y="64" width="140" height="26" rx="8" fill="#fdecea" stroke="#e2574c"/><text x="80" y="81" font-size="11" fill="#a1362c" text-anchor="middle" font-weight="400">(float)5 / 2  =  2.5</text><rect x="170" y="22" width="140" height="68" rx="8" fill="#e7f8ef" stroke="#35a86c"/><text x="240" y="48" font-size="11" fill="#1c6b45" text-anchor="middle" font-weight="400">加 (float) 后</text><text x="240" y="66" font-size="11" fill="#1c6b45" text-anchor="middle" font-weight="400">变浮点除法</text></svg>',
        points: [
          { t: "① 四种基本类型", d: "int（整型，一般 4 字节）、char（字符，1 字节）、float（单精度）、double（双精度）。选错类型会丢精度或溢出。" },
          { t: "② 整数除法会截断", d: "5/2 = 2，不是 2.5。两边都是 int 时结果也按 int 处理，小数部分直接砍掉，不是四舍五入。" },
          { t: "③ 取余 %", d: "7%3 = 1，只能用于整数。判断奇偶、循环取模都靠它。" },
          { t: "④ ++ 前置和后置", d: "++i 先加再用；i++ 先用再加。单独一行时没区别，混在表达式里差别很大。", code: "int i=1;\nprintf(\"%d\", i++);  // 先输出 1，之后 i=2\nprintf(\"%d\", ++i);  // i 先变 3，再输出 3" },
          { t: "⑤ 强制类型转换", d: "(float)5/2 得到 2.5，因为 5 先被转成 float，再做浮点除法。" }
        ],
        example: { code: "int a=5,b=2;\nprintf(\"%d\", a/b);\nprintf(\"%.1f\", (float)a/b);", out: "2\n2.5", d: "同一个式子，加不加 (float) 结果完全不同。" },
        pitfalls: ["以为 5/2 会四舍五入成 3", "把 % 用在 float 上（编译报错）", "搞混 ++i 和 i++ 的取值顺序"],
        check: [
          { q: "int a=5,b=2; printf(\"%d\", a/b); 输出？", options: ["2.5", "2", "3", "0"], answer: "B", why: "整数除法截断取整。" },
          { q: "两个整数相除会自动得到小数。", answer: "错", why: "结果是整数，小数部分被截断。" }
        ]
      },

      keypoints: [
        kp("k1", "基本类型：整型、字符型、实型", ["int", "char", "float", "double", "整型", "实型"]),
        kp("k2", "两个整数相除结果取整，取余用 %", ["取整", "整除", "取余", "%"]),
        kp("k3", "++i 先加后用，i++ 先用后加", ["++i", "i++", "先加", "先用"])
      ],
      traps: [{ pattern: "5/2\\s*=\\s*2\\.5|整数相除.*小数", desc: "两个 int 相除会截断取整，5/2 得 2，不是 2.5。" }],
      rebuttal: {
        claim: "两个整数相除，结果取整截断。",
        challenge: "5/2 不是 2.5 吗？我计算器按出来就是 2.5 啊。",
        hint: "两边都是 int 时，C 会做整数除法。"
      },
      transfer: {
        retell: { prompt: "为什么 5/2 在 C 里不等于 2.5？想得到 2.5 该怎么写？", kw: ["整数", "取整", "截断", "2.5", "强制转换", "float"] },
        judge: { prompt: "表达式 5/2 的值是 2.5。", answer: false, why: "整数除法结果是 2。" },
        solve: { stem: "int a=5,b=2; printf(\"%d\", a/b); 输出：", options: ["2.5", "2", "3", "0"], answer: "B", why: "整数除法截断取整。" }
      },
      links: { CONCEPT_CONFUSION: ["c-io"] }
    },
    {
      id: "c-io", audience: "college", course: "C 语言", title: "数据的输入输出", grade: "第3章",
      summary: "printf 用格式符输出；scanf 必须传变量地址；格式符和数据类型要对应。",
      lesson: {
        intro: "程序要跟人打交道，全靠 printf 和 scanf 这一进一出。",
        diagram: '<svg viewBox="0 0 320 96" xmlns="http://www.w3.org/2000/svg" font-family="-apple-system,PingFang SC,sans-serif"><rect x="6" y="30" width="90" height="36" rx="8" fill="#f3f7fc" stroke="#dfe8f2"/><text x="51" y="53" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">键盘输入</text><text x="112" y="53" font-size="13" fill="#7c8ba2" text-anchor="middle" font-weight="400">→</text><text x="112" y="44" font-size="9" fill="#e2574c" text-anchor="middle" font-weight="400">&a</text><rect x="128" y="30" width="70" height="36" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="163" y="53" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">a</text><rect x="214" y="30" width="100" height="36" rx="8" fill="#e7f8ef" stroke="#35a86c"/><text x="264" y="53" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">scanf 写入</text><text x="160" y="80" font-size="10" fill="#7c8ba2" text-anchor="middle" font-weight="400">scanf 要地址，printf 只要值</text></svg>',
        points: [
          { t: "① 常用格式符", d: "%d 整数、%f 浮点、%c 单个字符、%s 字符串、%.2f 保留两位小数。" },
          { t: "② scanf 必须带 &", d: "scanf 要把输入写进变量，所以得知道变量住在哪。写 scanf(\"%d\", a) 少个 &，程序大概率崩溃。" },
          { t: "③ 格式符要和类型对应", d: "用 %d 读 float 会读到垃圾值；用 %f 输出 int 结果也是乱的。" },
          { t: "④ 输入输出有缓冲区", d: "scanf 遇到空格、回车会停下，连续读字符时容易读到上次剩下的换行——这是初学者最常踩的坑。" }
        ],
        example: { code: "int age;\nscanf(\"%d\", &age);\nprintf(\"你今年 %d 岁\\n\", age);", out: "输入 18 → 你今年 18 岁", d: "& 取地址，printf 只用值不用地址。" },
        pitfalls: ["scanf 漏写 &", "printf 里写 &a（会输出地址）", "连续 scanf 字符时忘了吃掉换行"],
        check: [
          { q: "把输入的整数存进 a，正确写法是？", options: ["scanf(\"%d\", a)", "scanf(\"%d\", &a)", "scanf(a)", "scanf(&a)"], answer: "B", why: "scanf 需要地址。" },
          { q: "printf 输出时也需要给变量加 &。", answer: "错", why: "printf 只要值，不要地址。" }
        ]
      },

      keypoints: [
        kp("k1", "printf 用 %d %f %c %s 等格式符", ["printf", "%d", "%f", "%c", "%s", "格式符"]),
        kp("k2", "scanf 要传地址，int 用 &a", ["scanf", "&", "地址"]),
        kp("k3", "格式符与数据类型必须对应", ["对应", "格式", "类型"])
      ],
      traps: [{ pattern: "scanf\\([^)]*[^&\\w]a\\)|scanf.*不用&|scanf.*不写&", desc: "scanf 把输入存到变量里，必须传地址 &a。" }],
      rebuttal: {
        claim: "scanf 必须传变量的地址。",
        challenge: "printf 里我直接写 a 就行，scanf 为什么非要加个 &？",
        hint: "scanf 要往变量里写值，得知道它住在哪。"
      },
      transfer: {
        retell: { prompt: "printf 和 scanf 的参数有什么区别？为什么一个要 &，一个不要？", kw: ["地址", "&", "值", "scanf", "printf"] },
        judge: { prompt: "scanf(\"%d\", a) 可以把输入存进 a。", answer: false, why: "缺少 &，应该写 &a。" },
        solve: { stem: "输出字符应使用的格式符是：", options: ["%d", "%f", "%c", "%s"], answer: "C", why: "%c 输出单个字符。" }
      },
      links: { CONCEPT_CONFUSION: ["c-data"] }
    },
    {
      id: "c-if", audience: "college", course: "C 语言", title: "选择结构", grade: "第4章",
      summary: "if-else 就近匹配；switch 的 case 漏写 break 会穿透；逻辑运算有短路求值。",
      lesson: {
        intro: "程序要会「看情况办事」，这一章就是让代码分岔。",
        diagram: '<svg viewBox="0 0 320 96" xmlns="http://www.w3.org/2000/svg" font-family="-apple-system,PingFang SC,sans-serif"><rect x="6" y="28" width="64" height="34" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="38" y="50" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">case 1</text><rect x="88" y="28" width="64" height="34" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="120" y="50" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">case 2</text><rect x="170" y="28" width="64" height="34" rx="8" fill="#e7f8ef" stroke="#35a86c"/><text x="202" y="50" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">case 3</text><text x="234" y="50" font-size="9" fill="#1c6b45" text-anchor="middle" font-weight="400">break</text><text x="76" y="50" font-size="12" fill="#7c8ba2" text-anchor="middle" font-weight="400">→</text><text x="158" y="50" font-size="12" fill="#7c8ba2" text-anchor="middle" font-weight="400">→</text><text x="160" y="80" font-size="10" fill="#a1362c" text-anchor="middle" font-weight="400">没有 break 就一路穿透到 case 3</text></svg>',
        points: [
          { t: "① if-else 就近匹配", d: "else 总是和离它最近的、还没配对的 if 配对。多层嵌套时一定要加花括号，否则逻辑会跑偏。" },
          { t: "② = 和 == 差一个等号", d: "if(x=0) 是把 0 赋给 x，然后判断 0（假），永远不成立；比较必须写 ==。" },
          { t: "③ switch 的 case 要 break", d: "不写 break 会「穿透」，把后面所有 case 都执行一遍。这是考试最爱考的。" },
          { t: "④ 逻辑运算短路", d: "a && b：a 为假就不再算 b；a || b：a 为真就不再算 b。所以把「先判断是否为空」放前面。" }
        ],
        example: { code: "int x=2;\nswitch(x){\n  case 1: printf(\"A\");\n  case 2: printf(\"B\");\n  case 3: printf(\"C\"); break;\n}", out: "BC", d: "case 2 没有 break，穿透执行了 case 3。" },
        pitfalls: ["if(x=0) 当成比较", "switch 忘了 break", "把 & 和 && 混用"],
        check: [
          { q: "switch 中漏写 break 会导致？", options: ["编译错误", "只执行匹配的 case", "继续执行后面的 case", "跳出 switch"], answer: "C", why: "这就是 case 穿透。" },
          { q: "if(x=0) 可以正确判断 x 是否为 0。", answer: "错", why: "= 是赋值，比较要用 ==。" }
        ]
      },

      keypoints: [
        kp("k1", "if-else 就近匹配，必要时加花括号", ["就近", "花括号", "配对", "else"]),
        kp("k2", "switch 的每个 case 后要 break，否则穿透", ["switch", "break", "穿透"]),
        kp("k3", "&& || ! 有短路求值", ["&&", "||", "短路", "逻辑"])
      ],
      traps: [
        { pattern: "switch.*不需要\\s*break|case.*不用\\s*break", desc: "漏写 break 会继续执行后面的 case（穿透）。" },
        { pattern: "if\\s*\\(\\s*\\w+\\s*=\\s*[^=]", desc: "if(x=0) 是赋值不是比较，应该用 ==" }
      ],
      rebuttal: {
        claim: "switch 里每个 case 后面要写 break，否则会穿透。",
        challenge: "break 写不写不都一样吗？反正只匹配一个 case。",
        hint: "没有 break 会一路往下执行，直到遇到 break 或 switch 结束。"
      },
      transfer: {
        retell: { prompt: "说说 switch 漏写 break 会发生什么，以及 if 里 = 和 == 的区别。", kw: ["穿透", "break", "赋值", "比较", "=="] },
        judge: { prompt: "if(x=0) 能正确判断 x 是否为 0。", answer: false, why: "= 是赋值，比较要用 ==。" },
        solve: { stem: "switch 中漏写 break 会导致：", options: ["编译错误", "只执行匹配的 case", "继续执行后面的 case", "跳出 switch"], answer: "C", why: "这就是 case 穿透。" }
      },
      links: { CONCEPT_CONFUSION: ["c-loop"] }
    },
    {
      id: "c-loop", audience: "college", course: "C 语言", title: "循环结构", grade: "第5章",
      summary: "while 先判断后执行，do-while 至少执行一次；break 跳出整个循环，continue 只结束本次。",
      lesson: {
        intro: "重复的事交给循环，但要小心「差一」和「死循环」。",
        diagram: '<svg viewBox="0 0 320 96" xmlns="http://www.w3.org/2000/svg" font-family="-apple-system,PingFang SC,sans-serif"><polygon points="150,18 196,40 150,62 104,40" fill="#eaf1ff" stroke="#2e69e9"/><text x="150" y="44" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">i<3?</text><rect x="206" y="24" width="96" height="32" rx="8" fill="#e7f8ef" stroke="#35a86c"/><text x="254" y="45" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">打印 i; i++</text><text x="200" y="33" font-size="9" fill="#1c6b45" text-anchor="middle" font-weight="400">是</text><path d="M104 40 L60 40 L60 82 L150 82 L150 62" fill="none" stroke="#94a3b8" stroke-width="1.4" marker-end="url(#a)"/><text x="60" y="74" font-size="9" fill="#7c8ba2" text-anchor="middle" font-weight="400">循环回去</text></svg>',
        points: [
          { t: "① 三种循环", d: "while 先判断后执行；do-while 先执行一次再判断；for 把初始化、条件、更新写在一行，最适合次数明确的场景。" },
          { t: "② 循环次数怎么数", d: "for(i=1;i<=3;i++) 执行 3 次；for(i=0;i<n;i++) 执行 n 次。看的是条件成立了几次，不是 i 的终值。" },
          { t: "③ break vs continue", d: "break 直接跳出整个循环；continue 只跳过本次剩下的语句，继续下一次。" },
          { t: "④ 嵌套循环", d: "外层跑一次，内层跑一整轮。两层各 3 次，循环体执行 9 次。" }
        ],
        example: { code: "int i=0;\nwhile(i<3){ printf(\"%d\",i); i++; }", out: "012", d: "i 取 0、1、2，循环体执行 3 次。" },
        pitfalls: ["忘记更新循环变量导致死循环", "把 continue 当成 break", "for 里的分号写成逗号"],
        check: [
          { q: "do-while 循环体最少执行几次？", options: ["0 次", "1 次", "2 次", "取决于条件"], answer: "B", why: "先执行后判断，至少一次。" },
          { q: "continue 会立即结束整个循环。", answer: "错", why: "只结束本次，继续下一次。" }
        ]
      },

      keypoints: [
        kp("k1", "while 先判断后执行，do-while 至少执行一次", ["while", "do-while", "至少", "先判断"]),
        kp("k2", "for(初始化; 条件; 更新)", ["for", "初始化", "条件", "更新"]),
        kp("k3", "break 跳出循环，continue 结束本次", ["break", "continue", "跳出", "本次"])
      ],
      traps: [{ pattern: "break.*continue.*一样|continue.*跳出整个", desc: "continue 只结束本次循环，不跳出整个循环。" }],
      rebuttal: {
        claim: "do-while 至少执行一次循环体。",
        challenge: "条件一开始就是假，循环体不就不执行了吗？",
        hint: "do-while 先执行一次，再判断条件。"
      },
      transfer: {
        retell: { prompt: "while 和 do-while 的区别？break 和 continue 的区别？", kw: ["先判断", "至少", "跳出", "本次"] },
        judge: { prompt: "continue 会立即结束整个循环。", answer: false, why: "只结束本次，继续下一次。" },
        solve: { stem: "int i=0; while(i<3){printf(\"%d\",i); i++;} 输出：", options: ["123", "012", "0123", "死循环"], answer: "B", why: "i 从 0 到 2，输出 012。" }
      },
      links: { CONCEPT_CONFUSION: ["c-array"] }
    },
    {
      id: "c-array", audience: "college", course: "C 语言", title: "数组", grade: "第6章",
      summary: "下标从 0 开始，n 个元素最大下标是 n-1；二维数组按行优先存储；字符串以 '\\0' 结尾。",
      lesson: {
        intro: "一个变量存不下十个数据时，就该用数组了。",
        diagram: '<svg viewBox="0 0 320 96" xmlns="http://www.w3.org/2000/svg" font-family="-apple-system,PingFang SC,sans-serif"><rect x="16" y="26" width="50" height="34" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="41" y="48" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">1</text><rect x="74" y="26" width="50" height="34" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="99" y="48" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">2</text><rect x="132" y="26" width="50" height="34" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="157" y="48" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">3</text><rect x="190" y="26" width="50" height="34" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="215" y="48" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">4</text><rect x="248" y="26" width="50" height="34" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="273" y="48" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">5</text><text x="41" y="74" font-size="9" fill="#7c8ba2" text-anchor="middle" font-weight="400">a[0]</text><text x="99" y="74" font-size="9" fill="#7c8ba2" text-anchor="middle" font-weight="400">a[1]</text><text x="157" y="74" font-size="9" fill="#7c8ba2" text-anchor="middle" font-weight="400">a[2]</text><text x="215" y="74" font-size="9" fill="#7c8ba2" text-anchor="middle" font-weight="400">a[3]</text><text x="273" y="74" font-size="9" fill="#7c8ba2" text-anchor="middle" font-weight="400">a[4]</text><text x="160" y="18" font-size="9" fill="#7c8ba2" text-anchor="middle" font-weight="400">下标从 0 开始，最后一个是 a[4]</text></svg>',
        points: [
          { t: "① 下标从 0 开始", d: "int a[10] 有 10 个元素，下标是 0~9。用 a[10] 就是越界，可能改到别的变量，甚至崩溃。" },
          { t: "② 二维数组按行优先", d: "int b[2][3] 在内存里是 b[0][0]、b[0][1]、b[0][2]、b[1][0]……一行存完再下一行。" },
          { t: "③ 字符数组 = 字符串", d: "char s[]=\"abc\" 实际占 4 个字节，末尾自动加 '\\0'。strlen 不算 '\\0'，sizeof 算。" },
          { t: "④ 数组名不能整体赋值", d: "a = b 这种写法不合法，要用循环或 memcpy 逐个拷。" }
        ],
        example: { code: "char s[]=\"abc\";\nprintf(\"%d\", strlen(s));\nprintf(\"%d\", sizeof(s));", out: "3\n4", d: "strlen 数可见字符，sizeof 连 '\\0' 一起算。" },
        pitfalls: ["a[10] 越界以为是第 10 个元素", "忘记 '\\0' 导致字符串输出乱码"],
        check: [
          { q: "int a[10]; 合法下标的最大值是？", options: ["9", "10", "11", "不确定"], answer: "A", why: "下标 0~9。" },
          { q: "strlen(\"abc\") 的结果是 4。", answer: "错", why: "不计算结尾的 '\\0'，结果是 3。" }
        ]
      },

      keypoints: [
        kp("k1", "下标从 0 开始，最大下标是 n-1", ["下标", "0", "n-1", "越界"]),
        kp("k2", "二维数组按行优先存储", ["行优先", "二维", "行"]),
        kp("k3", "字符数组以 '\\0' 结尾，strlen 不数它", ["\\0", "结束符", "strlen"])
      ],
      traps: [{ pattern: "下标.*从\\s*1\\s*开始|最大下标.*\\bn\\b", desc: "下标从 0 开始，n 个元素最大下标是 n-1。" }],
      rebuttal: {
        claim: "int a[10] 的合法下标是 0 到 9。",
        challenge: "数组有 10 个元素，下标不就是 1 到 10 吗？",
        hint: "C 的下标从 0 开始，第 10 个元素下标是 9。"
      },
      transfer: {
        retell: { prompt: "为什么 int a[10] 最大只能用 a[9]？越界会怎样？", kw: ["0", "9", "越界", "n-1"] },
        judge: { prompt: "int a[5] 可以使用 a[5]。", answer: false, why: "越界了，最大是 a[4]。" },
        solve: { stem: "strlen(\"abc\") 的值是：", options: ["2", "3", "4", "不确定"], answer: "B", why: "不计算结尾的 '\\0'。" }
      },
      links: { CONCEPT_CONFUSION: ["c-ptr"] }
    },
    {
      id: "c-func", audience: "college", course: "C 语言", title: "函数", grade: "第7章",
      summary: "函数要先定义或声明再调用；参数是值传递；数组名作参数会退化为指针。",
      lesson: {
        intro: "把一段能复用的逻辑打包，就是函数。",
        diagram: '<svg viewBox="0 0 320 96" xmlns="http://www.w3.org/2000/svg" font-family="-apple-system,PingFang SC,sans-serif"><rect x="8" y="28" width="96" height="38" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="56" y="52" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">实参 a = 3</text><text x="120" y="52" font-size="11" fill="#7c8ba2" text-anchor="middle" font-weight="400">复制→</text><rect x="146" y="28" width="96" height="38" rx="8" fill="#fff4e5" stroke="#ef8d43"/><text x="194" y="52" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">形参 x = 3</text><text x="160" y="82" font-size="10" fill="#7c8ba2" text-anchor="middle" font-weight="400">改 x 不会影响 a，因为传的是副本</text></svg>',
        points: [
          { t: "① 定义、声明、调用", d: "定义写函数体；声明只写首部，告诉编译器「有这么个函数」；调用才真正执行。被调函数写在前面的，可以不声明。" },
          { t: "② 值传递：传的是副本", d: "函数里改形参，外面的实参不变。想让函数修改外部变量，得传地址（指针）。" },
          { t: "③ 返回值只有一个", d: "要返回多个值，用指针参数带出来，或者用结构体。" },
          { t: "④ 递归必须有终止条件", d: "自己调自己，没有终止条件就会栈溢出。" }
        ],
        example: { code: "int double_it(int x){ return x*2; }\nint main(){\n  int a=3;\n  printf(\"%d\", double_it(a));\n}", out: "6", d: "a 的值被复制给 x，x 变成 6 不影响 a。" },
        pitfalls: ["以为函数里改了参数外面就变了", "递归忘了写终止条件"],
        check: [
          { q: "函数内修改形参的值会改变实参吗？", options: ["会", "不会", "看情况", "取决于返回值"], answer: "B", why: "值传递只传副本。" },
          { q: "递归函数必须有终止条件。", answer: "对", why: "没有终止条件会无限递归。" }
        ]
      },

      keypoints: [
        kp("k1", "函数定义、声明、调用的顺序", ["定义", "声明", "调用"]),
        kp("k2", "参数是值传递，形参改变不影响实参", ["值传递", "形参", "实参"]),
        kp("k3", "数组名作参数退化为指针", ["数组名", "指针", "退化"])
      ],
      traps: [{ pattern: "形参.*改变.*实参|值传递.*改变实参", desc: "值传递只传副本，改形参不影响实参。" }],
      rebuttal: {
        claim: "值传递时，函数里改形参不会影响外面的实参。",
        challenge: "我在函数里把参数改成 100，外面怎么还是原值？",
        hint: "传进去的是副本，改副本不影响原件。"
      },
      transfer: {
        retell: { prompt: "什么是值传递？想让函数修改外面的变量该怎么办？", kw: ["副本", "值传递", "指针", "地址", "实参"] },
        judge: { prompt: "函数内修改形参的值会改变实参。", answer: false, why: "值传递只传副本。" },
        solve: { stem: "递归函数必须要有：", options: ["循环", "终止条件", "全局变量", "返回值"], answer: "B", why: "没有终止条件会无限递归。" }
      },
      links: { CONCEPT_CONFUSION: ["c-ptr"] }
    },
    {
      id: "c-ptr", audience: "college", course: "C 语言", title: "指针", grade: "第8章",
      summary: "指针变量存的是地址；& 取地址，* 取值；a[i] 等价于 *(a+i)；指针作参数能修改实参。",
      lesson: {
        intro: "指针是 C 的分水岭，但它其实只是一句话：存的是地址，不是值。",
        diagram: '<svg viewBox="0 0 320 96" xmlns="http://www.w3.org/2000/svg" font-family="-apple-system,PingFang SC,sans-serif"><rect x="8" y="32" width="70" height="34" rx="8" fill="#fff4e5" stroke="#ef8d43"/><text x="43" y="54" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">p</text><text x="43" y="66" font-size="8" fill="#a2621f" text-anchor="middle" font-weight="400">地址</text><path d="M84 49 L126 49" stroke="#2e69e9" stroke-width="1.6" marker-end="url(#a)"/><rect x="132" y="32" width="80" height="34" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="172" y="54" font-size="11" fill="#20314d" text-anchor="middle" font-weight="400">a = 10</text><text x="240" y="54" font-size="10" fill="#7c8ba2" text-anchor="middle" font-weight="400">*p 取值 → 10</text><text x="160" y="82" font-size="10" fill="#7c8ba2" text-anchor="middle" font-weight="400">& 取地址，* 取值</text></svg>',
        points: [
          { t: "① & 和 *", d: "&a 取 a 的地址；int *p = &a 让 p 指向 a；*p 就是顺着地址把值取出来。" },
          { t: "② 指针类型要对上", d: "int* 指向 int，char* 指向 char。类型不对，取出来的字节数和解释方式都会错。" },
          { t: "③ 下标与指针运算", d: "a[i] 等价于 *(a+i)。数组名在大多数表达式里会转换为首元素指针；数组和指针变量不是同一种对象。" },
          { t: "④ 指针作参数能改实参", d: "swap(int *a,int *b) 能交换外面的变量，swap(int a,int b) 不行——因为前者拿到的是地址。" }
        ],
        example: { code: "int a=10, *p=&a;\nprintf(\"%d\", *p);\n*p = 20;\nprintf(\"%d\", a);", out: "10\n20", d: "通过指针改值，原变量也跟着变。" },
        pitfalls: ["把 *p 当成 p 的值", "野指针：没初始化就解引用", "指针类型和指向的数据不一致"],
        check: [
          { q: "int a=10,*p=&a; *p 的值是？", options: ["地址", "10", "0", "编译错误"], answer: "B", why: "*p 取指针指向的值。" },
          { q: "指针变量可以直接存放整数 10。", answer: "错", why: "指针存地址，只有 0（NULL）可以赋值。" }
        ]
      },

      keypoints: [
        kp("k1", "指针变量存地址，& 取地址、* 取值", ["地址", "&", "*", "指针变量"]),
        kp("k2", "a[i] 等价于 *(a+i)", ["a[i]", "*(a+i)", "等价"]),
        kp("k3", "指针作参数可以修改实参", ["指针", "参数", "修改实参"])
      ],
      traps: [{ pattern: "(?:指针变量|指针|p)[^。；，,]{0,3}(?:存(?:储)?(?:的)?(?:是)?|就是)(?:a的|变量的)?值", desc: "指针变量存的是地址，不是值本身。" }],
      rebuttal: {
        claim: "指针变量里存的是地址，不是数据本身。",
        challenge: "int *p = &a; 那 *p 不就是 a 的值吗？说明它存的是值吧？",
        hint: "*p 是顺着地址取值，p 本身存的还是地址。"
      },
      transfer: {
        retell: { prompt: "p、*p、&a 分别是什么？为什么指针能修改实参？", kw: ["地址", "取值", "解引用", "实参"] },
        judge: { prompt: "指针变量可以直接存放一个整数 10。", answer: false, why: "指针存地址，不能直接存整数（除 0）。" },
        solve: { stem: "int a=10,*p=&a; printf(\"%d\", *p); 输出：", options: ["地址", "10", "0", "编译错误"], answer: "B", why: "*p 取 p 指向的值。" }
      },
      links: { CONCEPT_CONFUSION: ["c-array"] }
    },
    {
      id: "c-struct", audience: "college", course: "C 语言", title: "结构体与文件", grade: "第9-10章",
      summary: "struct 定义一种新类型，成员用 . 访问，指针用 ->；文件用 FILE*、fopen、fclose 操作。",
      lesson: {
        intro: "一个学生有姓名、年龄、成绩——得打包成一个整体，这就是结构体；存到硬盘上，就是文件。",
        diagram: '<svg viewBox="0 0 320 96" xmlns="http://www.w3.org/2000/svg" font-family="-apple-system,PingFang SC,sans-serif"><rect x="8" y="24" width="120" height="52" rx="8" fill="#eaf1ff" stroke="#2e69e9"/><text x="68" y="42" font-size="9" fill="#2e69e9" text-anchor="middle" font-weight="400">struct Student</text><text x="68" y="58" font-size="10" fill="#20314d" text-anchor="middle" font-weight="400">name: Tom</text><text x="68" y="72" font-size="10" fill="#20314d" text-anchor="middle" font-weight="400">age: 18</text><text x="146" y="54" font-size="13" fill="#7c8ba2" text-anchor="middle" font-weight="400">→</text><rect x="168" y="24" width="120" height="52" rx="8" fill="#e7f8ef" stroke="#35a86c"/><text x="228" y="42" font-size="9" fill="#1c6b45" text-anchor="middle" font-weight="400">FILE *fp</text><text x="228" y="58" font-size="10" fill="#20314d" text-anchor="middle" font-weight="400">fopen / fclose</text><text x="228" y="72" font-size="9" fill="#7c8ba2" text-anchor="middle" font-weight="400">存到硬盘</text></svg>',
        points: [
          { t: "① struct 是「自定义类型」", d: "struct Student{ char name[20]; int age; }; 定义的是类型，不是变量。用它声明变量：struct Student s;" },
          { t: "② . 和 -> 的区别", d: "普通变量用 s.name；指针用 p->name，等价于 (*p).name。" },
          { t: "③ typedef 起别名", d: "typedef struct Student Stu; 之后就能直接写 Stu s;" },
          { t: "④ 文件三步：打开、读写、关闭", d: "FILE *fp = fopen(\"a.txt\",\"r\"); 失败返回 NULL；用完必须 fclose，否则数据可能没写进磁盘。模式：r 只读、w 清空重写、a 追加。" }
        ],
        example: { code: "struct Student{ char name[20]; int age; };\nstruct Student s = {\"Tom\", 18};\nprintf(\"%s %d\", s.name, s.age);", out: "Tom 18", d: "结构体把不同类型的数据打包在一起。" },
        pitfalls: ["fopen 后不判断 NULL", "用完忘记 fclose", "对指针用 . 而不是 ->"],
        check: [
          { q: "结构体指针访问成员用哪个运算符？", options: [".", "->", "::", "&"], answer: "B", why: "p->name 等价于 (*p).name。" },
          { q: "fopen 打开失败时返回 NULL。", answer: "对", why: "所以必须判断 fp == NULL。" }
        ]
      },

      keypoints: [
        kp("k1", "struct 定义类型，成员用 . 访问", ["struct", "成员", "."]),
        kp("k2", "结构体指针用 -> 访问成员", ["->", "指针"]),
        kp("k3", "文件操作：fopen 打开、fclose 关闭，失败返回 NULL", ["fopen", "fclose", "NULL", "FILE"])
      ],
      traps: [{ pattern: "fopen.*失败.*返回\\s*0(?!\\s*即)|fopen.*不用关闭", desc: "fopen 失败返回 NULL，用完必须 fclose。" }],
      rebuttal: {
        claim: "结构体指针访问成员要用 ->，普通变量用 .",
        challenge: "都用点不就行了？为什么还要搞个箭头？",
        hint: "p->name 等价于 (*p).name，箭头是语法糖。"
      },
      transfer: {
        retell: { prompt: "结构体变量和结构体指针访问成员分别怎么写？文件打开后为什么要关？", kw: ["->", ".", "fclose", "关闭"] },
        judge: { prompt: "fopen 打开失败时返回 NULL。", answer: true, why: "所以要判断 fp == NULL。" },
        solve: { stem: "以只读方式打开文件的模式是：", options: ["\"w\"", "\"r\"", "\"a\"", "\"rb+\""], answer: "B", why: "\"r\" 是只读。" }
      },
      links: { CONCEPT_CONFUSION: ["c-ptr"] }
    }
  ];

  /* ---------------- 习题集（30 题，按章） ---------------- */

  var QUESTIONS = [
    // 第1章
    { id: "c1-1", topicId: "c-intro", level: 1, chapter: "第1章", type: "choice", difficulty: 1,
      stem: "C 程序的执行从哪个函数开始？", options: ["main", "printf", "#include", "第一个定义的函数"], answer: "A",
      why: "main 是程序入口，有且只有一个。" },
    { id: "c1-2", topicId: "c-intro", level: 1, chapter: "第1章", type: "judge", difficulty: 1,
      stem: "C 源程序保存后可以直接运行，不需要编译。", answer: "错",
      why: "C 是编译型语言，必须编译、连接后才能运行。" },
    { id: "c1-3", topicId: "c-intro", level: 1, chapter: "第1章", type: "blank", difficulty: 1,
      stem: "C 语句的结束符号是 ______。", answer: "；", answers: [";", "；"],
      why: "每条语句以分号结束，中文分号会编译报错。" },

    // 第2章
    { id: "c2-1", topicId: "c-algo", level: 1, chapter: "第2章", type: "judge", difficulty: 1,
      stem: "一个算法可以没有输入。", answer: "对",
      why: "可以没有输入，但必须有输出。" },
    { id: "c2-2", topicId: "c-algo", level: 1, chapter: "第2章", type: "choice", difficulty: 1,
      stem: "下列不属于算法特性的是：", options: ["有穷性", "确定性", "可行性", "无限性"], answer: "D",
      why: "算法必须在有穷步内结束。" },
    { id: "c2-3", topicId: "c-algo", level: 1, chapter: "第2章", type: "blank", difficulty: 2,
      stem: "三种基本结构是顺序结构、选择结构和 ______ 结构。", answer: "循环",
      why: "任何算法都可以用这三种结构组合表示。" },

    // 第3章
    { id: "c3-1", topicId: "c-data", level: 1, chapter: "第3章", type: "code", difficulty: 2,
      stem: "int a=5,b=2; printf(\"%d\", a/b); 输出结果是？", answer: "2",
      why: "两个 int 相除会截断取整。" },
    { id: "c3-2", topicId: "c-data", level: 1, chapter: "第3章", type: "blank", difficulty: 1,
      stem: "表达式 7%3 的值是 ______。", answer: "1",
      why: "% 是取余，7 除以 3 余 1。" },
    { id: "c3-3", topicId: "c-data", level: 2, chapter: "第3章", type: "choice", difficulty: 2,
      stem: "表达式 3.5 + 2/3 的值是：", options: ["3.5", "4.166", "3.0", "4"], answer: "A",
      why: "2/3 先做整数除法得 0，再加 3.5。" },

    // 第3章输入输出
    { id: "c4-1", topicId: "c-io", level: 1, chapter: "第3章", type: "choice", difficulty: 1,
      stem: "把输入的整数存进变量 a，正确写法是：", options: ["scanf(\"%d\", a)", "scanf(\"%d\", &a)", "scanf(a)", "scanf(&a)"], answer: "B",
      why: "scanf 需要地址。" },
    { id: "c4-2", topicId: "c-io", level: 1, chapter: "第3章", type: "blank", difficulty: 1,
      stem: "输出单个字符使用的格式符是 ______。", answer: "%c", answers: ["%c", "c"],
      why: "%c 输出字符，%s 输出字符串。" },
    { id: "c4-3", topicId: "c-io", level: 2, chapter: "第3章", type: "code", difficulty: 2,
      stem: "printf(\"%.2f\", 3.14159); 输出结果是？", answer: "3.14",
      why: "%.2f 保留两位小数并四舍五入。" },

    // 第4章
    { id: "c5-1", topicId: "c-if", level: 1, chapter: "第4章", type: "choice", difficulty: 2,
      stem: "switch 语句中漏写 break 会导致：", options: ["编译错误", "只执行匹配的 case", "继续执行后面的 case", "直接跳出 switch"], answer: "C",
      why: "这就是 case 穿透。" },
    { id: "c5-2", topicId: "c-if", level: 3, chapter: "第4章", type: "judge", difficulty: 2,
      stem: "if(x=0) 可以正确判断 x 是否等于 0。", answer: "错",
      why: "= 是赋值，比较要用 ==。" },
    { id: "c5-3", topicId: "c-if", level: 1, chapter: "第4章", type: "blank", difficulty: 1,
      stem: "C 语言中逻辑与运算符是 ______。", answer: "&&",
      why: "&& 是逻辑与，& 是按位与。" },

    // 第5章
    { id: "c6-1", topicId: "c-loop", level: 2, chapter: "第5章", type: "code", difficulty: 2,
      stem: "int i=0; while(i<3){printf(\"%d\",i); i++;} 输出结果是？", answer: "012", answers: ["012"],
      why: "i 取 0、1、2，循环 3 次。" },
    { id: "c6-2", topicId: "c-loop", level: 1, chapter: "第5章", type: "choice", difficulty: 1,
      stem: "do-while 循环体最少执行几次？", options: ["0 次", "1 次", "2 次", "取决于条件"], answer: "B",
      why: "先执行后判断，至少一次。" },
    { id: "c6-3", topicId: "c-loop", level: 1, chapter: "第5章", type: "blank", difficulty: 1,
      stem: "结束本次循环、继续下一次的语句是 ______。", answer: "continue",
      why: "break 是跳出整个循环。" },

    // 第6章
    { id: "c7-1", topicId: "c-array", level: 1, chapter: "第6章", type: "blank", difficulty: 1,
      stem: "int a[10]; 合法下标的最大值是 ______。", answer: "9",
      why: "下标 0~9，共 10 个元素。" },
    { id: "c7-2", topicId: "c-array", level: 3, chapter: "第6章", type: "code", difficulty: 2,
      stem: "char s[]=\"abc\"; printf(\"%d\", strlen(s)); 输出结果是？", answer: "3",
      why: "strlen 不计算结尾的 '\\0'。" },
    { id: "c7-3", topicId: "c-array", level: 1, chapter: "第6章", type: "judge", difficulty: 1,
      stem: "int a[5] 可以访问 a[5]。", answer: "错",
      why: "越界，最大是 a[4]。" },

    // 第7章
    { id: "c8-1", topicId: "c-func", level: 3, chapter: "第7章", type: "judge", difficulty: 2,
      stem: "函数内修改形参的值会改变实参。", answer: "错",
      why: "值传递只传副本。" },
    { id: "c8-2", topicId: "c-func", level: 1, chapter: "第7章", type: "choice", difficulty: 1,
      stem: "递归函数必须有：", options: ["循环", "终止条件", "全局变量", "返回值"], answer: "B",
      why: "没有终止条件会无限递归。" },
    { id: "c8-3", topicId: "c-func", level: 3, chapter: "第7章", type: "blank", difficulty: 2,
      stem: "返回值类型由函数的 ______ 决定。", answer: "定义", answers: ["定义", "首部", "函数首部", "函数定义"],
      why: "函数首部写明了返回类型。" },

    // 第8章
    { id: "c9-1", topicId: "c-ptr", level: 2, chapter: "第8章", type: "code", difficulty: 2,
      stem: "int a=10,*p=&a; printf(\"%d\", *p); 输出结果是？", answer: "10",
      why: "*p 取指针指向的值。" },
    { id: "c9-2", topicId: "c-ptr", level: 1, chapter: "第8章", type: "blank", difficulty: 1,
      stem: "取变量地址使用的运算符是 ______。", answer: "&",
      why: "& 取地址，* 解引用。" },
    { id: "c9-3", topicId: "c-ptr", level: 1, chapter: "第8章", type: "judge", difficulty: 2,
      stem: "指针变量可以直接存放整数 10。", answer: "错",
      why: "指针存地址，只有 0（NULL）可以赋值。" },

    // 第9-10章
    { id: "c10-1", topicId: "c-struct", level: 3, chapter: "第9章", type: "blank", difficulty: 2,
      stem: "结构体指针访问成员使用的运算符是 ______。", answer: "->", answers: ["->", "-＞", "→"],
      why: "p->name 等价于 (*p).name。" },
    { id: "c10-2", topicId: "c-struct", level: 1, chapter: "第10章", type: "choice", difficulty: 1,
      stem: "以只读方式打开文件应使用：", options: ["\"w\"", "\"r\"", "\"a\"", "\"rb+\""], answer: "B",
      why: "\"r\" 只读，\"w\" 会清空文件。" },
    { id: "c10-3", topicId: "c-struct", level: 1, chapter: "第10章", type: "judge", difficulty: 1,
      stem: "fopen 打开失败时返回 NULL。", answer: "对",
      why: "所以必须判断 fp == NULL。" },

    { id: "c1-4", topicId: "c-intro", level: 1, chapter: "第1章", type: "choice", stem: "把源程序变成可执行文件的正确顺序是：", options: ["运行→编译→连接", "编辑→编译→连接→运行", "连接→编译→运行", "编译→编辑→运行"], answer: "B", why: "先写代码，再编译成目标文件，连接成可执行文件，最后运行。" },
    { id: "c1-5", topicId: "c-intro", level: 1, chapter: "第1章", type: "judge", stem: ".obj 文件是可以直接运行的可执行文件。", answer: "错", why: ".obj 是目标文件，还要连接才能生成可执行文件。" },

    { id: "c2-4", topicId: "c-algo", level: 1, chapter: "第2章", type: "choice", stem: "流程图中菱形框表示：", options: ["处理", "判断", "输入输出", "开始结束"], answer: "B", why: "菱形是判断，矩形是处理，平行四边形是输入输出。" },
    { id: "c2-5", topicId: "c-algo", level: 1, chapter: "第2章", type: "blank", stem: "算法必须在有限步内结束，这个特性叫 ______ 性。", answer: "有穷", why: "有穷性，也叫有限性。" },

    { id: "c3-4", topicId: "c-data", level: 2, chapter: "第3章", type: "blank", stem: "int i=1; 执行 printf(\"%d\", i++); 输出 ______。", answer: "1", why: "i++ 是先用后加，先输出 1，之后 i 才变 2。" },
    { id: "c3-5", topicId: "c-data", level: 3, chapter: "第3章", type: "choice", stem: "想让 5/2 得到 2.5，正确写法是：", options: ["5/2", "(float)5/2", "5%2", "5/2.0 以外的都不行"], answer: "B", why: "把 5 转成 float 后做浮点除法。" },

    { id: "c4-4", topicId: "c-io", level: 1, chapter: "第3章", type: "judge", stem: "printf 输出变量时也要在变量前加 &。", answer: "错", why: "printf 只需要值，scanf 才需要地址。" },
    { id: "c4-5", topicId: "c-io", level: 2, chapter: "第3章", type: "blank", stem: "输出字符串使用的格式符是 ______。", answer: "%s", why: "%s 输出字符串，%c 输出单个字符。" },

    { id: "c5-4", topicId: "c-if", level: 2, chapter: "第4章", type: "code", stem: "int a=3; if(a>2) printf(\"A\"); else printf(\"B\"); 输出结果是？", answer: "A", why: "3>2 成立，执行 if 分支。" },
    { id: "c5-5", topicId: "c-if", level: 2, chapter: "第4章", type: "blank", stem: "C 语言中的条件运算符是 ______。", answer: "?:", why: "表达式1 ? 表达式2 : 表达式3。" },

    { id: "c6-4", topicId: "c-loop", level: 2, chapter: "第5章", type: "code", stem: "for(i=1;i<=3;i++) printf(\"%d\", i); 输出结果是？", answer: "123", why: "i 取 1、2、3，共 3 次。" },
    { id: "c6-5", topicId: "c-loop", level: 3, chapter: "第5章", type: "choice", stem: "for(i=0;i<5;i++) 循环体执行几次？", options: ["4 次", "5 次", "6 次", "无限次"], answer: "B", why: "i 取 0、1、2、3、4，共 5 次。" },

    { id: "c7-4", topicId: "c-array", level: 2, chapter: "第6章", type: "code", stem: "int a[3]={1,2,3}; printf(\"%d\", a[1]); 输出结果是？", answer: "2", why: "下标从 0 开始，a[1] 是第二个元素。" },
    { id: "c7-5", topicId: "c-array", level: 2, chapter: "第6章", type: "choice", stem: "二维数组 a[2][3] 一共有多少个元素？", options: ["5", "6", "23", "8"], answer: "B", why: "2 行 3 列，共 6 个。" },

    { id: "c8-4", topicId: "c-func", level: 2, chapter: "第7章", type: "code", stem: "int f(int x){return x*2;} printf(\"%d\", f(3)); 输出结果是？", answer: "6", why: "3 被复制给 x，返回 6。" },
    { id: "c8-5", topicId: "c-func", level: 1, chapter: "第7章", type: "judge", stem: "函数可以没有返回值。", answer: "对", why: "返回值类型写 void 即可。" },

    { id: "c9-4", topicId: "c-ptr", level: 3, chapter: "第8章", type: "blank", stem: "数组元素 a[i] 用指针表示是 ______。", answer: "*(a+i)", answers: ["*(a+i)", "*(a + i)"], why: "数组名退化为首地址，a[i] 等价于 *(a+i)。" },
    { id: "c9-5", topicId: "c-ptr", level: 2, chapter: "第8章", type: "judge", stem: "指针可以指向数组中的某个元素。", answer: "对", why: "int *p = a; 或 p = &a[2]; 都可以。" },

    { id: "c10-4", topicId: "c-struct", level: 2, chapter: "第10章", type: "choice", stem: "关闭文件使用的函数是：", options: ["fclose", "closefile", "fend", "fopen"], answer: "A", why: "fclose(fp) 关闭文件并刷新缓冲区。" },
    { id: "c10-5", topicId: "c-struct", level: 1, chapter: "第9章", type: "blank", stem: "结构体变量访问成员使用的运算符是 ______。", answer: ".", why: "变量用点，指针用箭头。" },

    { id: "c3-6", topicId: "c-data", level: 2, chapter: "第3章", type: "fill",
      stem: "补全代码：让 a=5,b=2 时输出 2.5。\nprintf(\"%.1f\", ______ );",
      answer: "(float)a/b", answers: ["(float)a/b", "(float)a / b", "a*1.0/b", "(double)a/b"],
      why: "把 a 先转成浮点，再做除法。" },
    { id: "c6-6", topicId: "c-loop", level: 2, chapter: "第5章", type: "fill",
      stem: "补全条件：让循环输出 1 到 5。\nint i=1; while( ______ ){ printf(\"%d\", i); i++; }",
      answer: "i<=5", answers: ["i<=5", "i<=5", "i<6"],
      why: "i 从 1 到 5，条件写 i<=5 或 i<6。" },
    { id: "c9-6", topicId: "c-ptr", level: 2, chapter: "第8章", type: "fill",
      stem: "补全代码：通过指针 p 输出变量 a 的值 10。\nint a=10, *p=&a;\nprintf(\"%d\", ______ );",
      answer: "*p", answers: ["*p"], why: "*p 解引用，取出 p 指向的值。" },

    { id: "c4-p1", topicId: "c-if", level: 3, chapter: "第4章", type: "program",
      stem: "编写程序：读入一个整数 n，如果是偶数输出「偶数」，否则输出「奇数」。",
      must: ["scanf", "if", "%", "printf"], not: ["if(n=0)"],
      reference: "int n;\nscanf(\"%d\", &n);\nif (n % 2 == 0) printf(\"偶数\");\nelse printf(\"奇数\");",
      why: "判断偶数用 n%2==0，注意别写成赋值。" },

    { id: "c5-p1", topicId: "c-loop", level: 3, chapter: "第5章", type: "program",
      stem: "编写程序：求 1+2+…+100 的和并输出。",
      must: ["for", "printf", "sum"], not: [],
      reference: "int i, sum = 0;\nfor (i = 1; i <= 100; i++) sum += i;\nprintf(\"%d\", sum);",
      why: "循环累加，sum 必须初始化为 0。" },

    { id: "c6-p1", topicId: "c-array", level: 3, chapter: "第6章", type: "program",
      stem: "编写程序：读入 5 个整数放进数组，输出其中的最大值。",
      must: ["for", "a[", "if", "printf"], not: [],
      reference: "int a[5], i, max;\nfor (i = 0; i < 5; i++) scanf(\"%d\", &a[i]);\nmax = a[0];\nfor (i = 1; i < 5; i++) if (a[i] > max) max = a[i];\nprintf(\"%d\", max);",
      why: "max 先取第一个元素，再逐个比较。" },

    { id: "c7-p1", topicId: "c-func", level: 3, chapter: "第7章", type: "program",
      stem: "编写函数：int fact(int n) 返回 n 的阶乘，并在 main 中调用输出。",
      must: ["int fact", "return", "fact("], not: [],
      reference: "int fact(int n){\n  int r = 1, i;\n  for (i = 1; i <= n; i++) r *= i;\n  return r;\n}",
      why: "循环累乘，最后 return。" },

    { id: "c8-p1", topicId: "c-ptr", level: 3, chapter: "第8章", type: "program",
      stem: "编写函数：void swap(int *a, int *b) 交换两个变量的值，并在 main 中验证。",
      must: ["void swap", "*", "int"], not: ["swap(int a, int b)"],
      reference: "void swap(int *a, int *b){\n  int t = *a; *a = *b; *b = t;\n}",
      why: "必须传指针，函数体里用 * 解引用。" },

    { id: "c10-p1", topicId: "c-struct", level: 3, chapter: "第9章", type: "program",
      stem: "编写程序：定义一个学生结构体（姓名、年龄），读入后输出。",
      must: ["struct", "scanf", "printf", "."], not: [],
      reference: "struct Stu{ char name[20]; int age; };\nstruct Stu s;\nscanf(\"%s %d\", s.name, &s.age);\nprintf(\"%s %d\", s.name, s.age);",
      why: "字符串数组名本身就是地址，不用加 &。" }
  ];

  var CHAPTERS = [];
  TOPICS.forEach(function (t) {
    var qs = QUESTIONS.filter(function (q) { return q.topicId === t.id; });
    t.questions = qs.slice(0, 2).map(function (q) {
      return { year: "", stem: q.stem, answer: q.answer, options: q.options || [] };
    });
    CHAPTERS.push({ id: t.id, chapter: t.grade, title: t.title, count: qs.length });
  });

  if (E && E.registerTopics) E.registerTopics(TOPICS);

  return {
    topics: TOPICS,
    questions: QUESTIONS,
    chapters: CHAPTERS,
    byChapter: function (topicId) { return QUESTIONS.filter(function (q) { return q.topicId === topicId; }); },
    get: function (id) { return QUESTIONS.filter(function (q) { return q.id === id; })[0]; }
  };
});
