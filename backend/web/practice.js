(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./c-course.js'), require('./math-course.js'));
  else root.PracticeBank = factory(root.CCourse, root.MathCourse);
})(typeof self !== 'undefined' ? self : this, function (C, M) {
  'use strict';
  function q(id, topicId, level, stem, options, answer, why) {
    return { id: id, topicId: topicId, level: level, type: 'choice', stem: stem, options: options, answer: answer, why: why };
  }
  var extra = [
    q('c1-extra-2','c-intro',2,'编译与连接的顺序是？',['先连接后编译','先编译后连接','只需连接','两个步骤都可以省略'],'B','编译生成目标文件，连接再生成可执行文件。'),
    q('c1-extra-3','c-intro',3,'同一 C 程序定义两个 main 函数会怎样？',['从第一个 main 开始','从第二个 main 开始','重复定义导致无法正常构建','两个 main 同时运行'],'C','程序只能有一个入口函数 main。'),
    q('c2-extra-3','c-algo',3,'某算法的循环条件永远成立且没有退出语句，主要违反哪个特性？',['有穷性','确定性','输入性','输出性'],'A','算法必须在有限步骤内结束。'),
    q('c3io-extra-3','c-io',3,'int x; scanf("%d", x); 的主要问题是？',['缺少分号','应传入 &x','%d 不能读整数','变量名不能是 x'],'B','scanf 需要变量地址，写成 scanf("%d", &x)。'),
    q('m1-1','math-limit',1,'lim f 与 lim g 的和可以拆开计算，前提是？',['两个极限都存在','只要 f 连续','只要 g 连续','分母不为零'],'A','和的法则要求两个极限分别存在。'),
    q('m1-2','math-limit',1,'使用商的极限法则，还必须满足什么？',['分子极限为零','分母极限不为零','分子分母都趋于零','函数可导'],'B','分母极限为零时不能直接使用商的法则。'),
    q('m1-3','math-limit',2,'lim(x→2) (x²−4)/(x−2) 等于？',['0','2','4','不存在'],'C','先约去 x−2，再令 x 趋近 2，得到 4。'),
    q('m1-4','math-limit',2,'lim(x→0) sin(3x)/x 等于？',['0','1','3','不存在'],'C','写成 3·sin(3x)/(3x)，结果为 3。'),
    q('m1-5','math-limit',3,'lim(x→0) (√(1+x)−1)/x 等于？',['0','1/2','1','不存在'],'B','分子有理化后等于 1/(√(1+x)+1)，极限为 1/2。'),
    q('m1-6','math-limit',3,'lim(x→0) (1−cos x)/x² 等于？',['0','1/2','1','不存在'],'B','用 1−cos x=2sin²(x/2)，结果为 1/2。'),
    q('m2-1','math-derivative',1,'导数在定义上是什么？',['函数值','差商的极限','左右极限的和','割线斜率本身'],'B','导数是自变量增量趋于零时差商的极限。'),
    q('m2-2','math-derivative',1,'f(x)=|x| 在 x=0 处？',['可导','连续但不可导','不连续','没有定义'],'B','左右导数分别为 −1 和 1。'),
    q('m2-3','math-derivative',2,'f(x)=x² 在 x=3 处的导数是？',['3','6','9','不存在'],'B','f′(x)=2x，所以 f′(3)=6。'),
    q('m2-4','math-derivative',2,'函数在某点可导，必然意味着？',['该点连续','该点是极值','二阶导存在','左右函数值相等但不连续'],'A','可导必连续，逆命题不成立。'),
    q('m2-5','math-derivative',3,'f(x)=x|x| 在 x=0 处的导数是？',['−1','0','1','不存在'],'B','差商为 |x|，趋近 0 时极限为 0。'),
    q('m2-6','math-derivative',3,'f(x)=x^(1/3) 在 x=0 处是否可导？',['可导且导数为0','可导且导数为1','不可导，差商无有限极限','不连续'],'C','差商为 1/|x|^(2/3)，不收敛到有限值。')
  ];
  var questions = (C ? C.questions : []).concat(extra, M.questions);
  function level(item) { return item.difficulty || item.level; }
  function byTopic(topicId) { return questions.filter(function (item) { return item.topicId === topicId; }); }
  function byCourse(course) {
    var prefix = course === 'C 语言' ? 'c-' : course === '高等数学' ? 'math-' : '';
    return prefix ? questions.filter(function (item) { return item.topicId.startsWith(prefix); }) : [];
  }
  function check(item, answer) {
    if (item.type === 'program') return null;
    var normalized = String(answer || '').trim().replace(/\s+/g, '');
    var accepted = (item.answers || [item.answer]).map(function (value) { return String(value).trim().replace(/\s+/g, ''); });
    return accepted.indexOf(normalized) >= 0;
  }
  return { questions: questions, byTopic: byTopic, byCourse: byCourse, level: level, check: check };
});
