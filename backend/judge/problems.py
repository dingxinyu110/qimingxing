"""C 语言题库（PTA 风格）：题面 + 测试点 + 参考答案。

每个测试点都带输入和期望输出；selfcheck 会用参考答案跑一遍，
全部通过才说明题目和测试数据是自洽的。
"""

from typing import Any, Dict, List

PROBLEMS: List[Dict[str, Any]] = [
    {
        "id": "a-plus-b",
        "title": "A + B",
        "difficulty": "入门",
        "tags": ["输入输出", "整数"],
        "desc": "读入两个整数 a 和 b，输出它们的和。",
        "input_desc": "一行，两个整数 a、b（-10^9 ≤ a,b ≤ 10^9），用空格分隔。",
        "output_desc": "一个整数，表示 a+b。",
        "samples": [{"in": "1 2\n", "out": "3\n"}],
        "tests": [
            {"in": "1 2\n", "out": "3", "name": "样例"},
            {"in": "-5 8\n", "out": "3", "name": "负数"},
            {"in": "1000000000 1000000000\n", "out": "2000000000", "name": "大数"},
        ],
        "reference": "#include <stdio.h>\nint main(void){long long a,b;scanf(\"%lld %lld\",&a,&b);printf(\"%lld\\n\",a+b);return 0;}\n",
    },
    {
        "id": "prime",
        "title": "素数判断",
        "difficulty": "简单",
        "tags": ["循环", "数学"],
        "desc": "读入一个正整数 n，判断它是否为素数。",
        "input_desc": "一行，一个整数 n（1 ≤ n ≤ 100000）。",
        "output_desc": "若 n 是素数输出 YES，否则输出 NO。",
        "samples": [{"in": "7\n", "out": "YES\n"}],
        "tests": [
            {"in": "7\n", "out": "YES", "name": "样例"},
            {"in": "1\n", "out": "NO", "name": "边界 1"},
            {"in": "97\n", "out": "YES", "name": "较大素数"},
            {"in": "100\n", "out": "NO", "name": "合数"},
        ],
        "reference": (
            "#include <stdio.h>\n"
            "int main(void){\n"
            "  int n; scanf(\"%d\",&n);\n"
            "  if(n<2){printf(\"NO\\n\");return 0;}\n"
            "  for(int i=2;(long long)i*i<=n;i++) if(n%i==0){printf(\"NO\\n\");return 0;}\n"
            "  printf(\"YES\\n\"); return 0;\n"
            "}\n"
        ),
    },
    {
        "id": "gcd",
        "title": "最大公约数",
        "difficulty": "简单",
        "tags": ["循环", "数学"],
        "desc": "读入两个正整数，求它们的最大公约数。",
        "input_desc": "一行，两个正整数 a、b（1 ≤ a,b ≤ 10^9）。",
        "output_desc": "一个整数，表示 a 与 b 的最大公约数。",
        "samples": [{"in": "12 18\n", "out": "6\n"}],
        "tests": [
            {"in": "12 18\n", "out": "6", "name": "样例"},
            {"in": "7 13\n", "out": "1", "name": "互质"},
            {"in": "1000000000 500000000\n", "out": "500000000", "name": "大数"},
        ],
        "reference": (
            "#include <stdio.h>\n"
            "long long g(long long a,long long b){while(b){long long t=a%b;a=b;b=t;}return a;}\n"
            "int main(void){long long a,b;scanf(\"%lld %lld\",&a,&b);printf(\"%lld\\n\",g(a,b));return 0;}\n"
        ),
    },
    {
        "id": "reverse-array",
        "title": "逆序输出数组",
        "difficulty": "简单",
        "tags": ["数组", "循环"],
        "desc": "读入 n 个整数，按输入相反的顺序输出。",
        "input_desc": "第一行一个整数 n（1 ≤ n ≤ 1000）；第二行 n 个整数，用空格分隔。",
        "output_desc": "一行，逆序后的 n 个整数，用单个空格分隔，行末不要多余空格。",
        "samples": [{"in": "3\n1 2 3\n", "out": "3 2 1\n"}],
        "tests": [
            {"in": "3\n1 2 3\n", "out": "3 2 1", "name": "样例"},
            {"in": "1\n42\n", "out": "42", "name": "单个"},
            {"in": "5\n-1 0 3 0 9\n", "out": "9 0 3 0 -1", "name": "含重复与负数"},
        ],
        "reference": (
            "#include <stdio.h>\n"
            "int a[1005];\n"
            "int main(void){int n;scanf(\"%d\",&n);for(int i=0;i<n;i++)scanf(\"%d\",&a[i]);\n"
            "for(int i=n-1;i>=0;i--){printf(\"%d\",a[i]);if(i)printf(\" \");}\nprintf(\"\\n\");return 0;}\n"
        ),
    },
    {
        "id": "count-digit",
        "title": "统计数字字符",
        "difficulty": "中等",
        "tags": ["字符串", "字符判断"],
        "desc": "读入一行文本，统计其中数字字符（0~9）的个数。",
        "input_desc": "一行字符串，长度不超过 1000，可能包含空格、字母和数字。",
        "output_desc": "一个整数，表示数字字符的个数。",
        "samples": [{"in": "abc123\n", "out": "3\n"}],
        "tests": [
            {"in": "abc123\n", "out": "3", "name": "样例"},
            {"in": "no digits here\n", "out": "0", "name": "没有数字"},
            {"in": "2024-10-01 08:30\n", "out": "12", "name": "含空格与符号"},
        ],
        "reference": (
            "#include <stdio.h>\n"
            "int main(void){char s[1100];if(!fgets(s,sizeof(s),stdin)){printf(\"0\\n\");return 0;}\n"
            "int c=0;for(int i=0;s[i];i++)if(s[i]>='0'&&s[i]<='9')c++;printf(\"%d\\n\",c);return 0;}\n"
        ),
    },
    {
        "id": "factorial",
        "title": "递归求阶乘",
        "difficulty": "中等",
        "tags": ["递归", "函数"],
        "desc": "用递归函数计算 n!（n ≤ 12）。",
        "input_desc": "一行，一个整数 n（0 ≤ n ≤ 12）。",
        "output_desc": "一个整数，表示 n 的阶乘。",
        "samples": [{"in": "5\n", "out": "120\n"}],
        "tests": [
            {"in": "5\n", "out": "120", "name": "样例"},
            {"in": "0\n", "out": "1", "name": "0 的阶乘"},
            {"in": "12\n", "out": "479001600", "name": "上限"},
        ],
        "reference": (
            "#include <stdio.h>\n"
            "long long f(int n){return n<=1?1:n*f(n-1);}\n"
            "int main(void){int n;scanf(\"%d\",&n);printf(\"%lld\\n\",f(n));return 0;}\n"
        ),
    },
    {
        "id": "palindrome",
        "title": "回文字符串",
        "difficulty": "中等",
        "tags": ["字符串", "循环"],
        "desc": "读入一行只包含字母和数字的字符串，判断它是否是回文串。忽略大小写后，从左到右和从右到左读到的内容相同即可判定为回文。",
        "input_desc": "一行字符串，长度不超过 1000，只包含英文字母和数字。",
        "output_desc": "是回文串输出 YES，否则输出 NO。",
        "samples": [{"in": "Level\n", "out": "YES\n"}],
        "tests": [
            {"in": "Level\n", "out": "YES", "name": "样例"},
            {"in": "hello\n", "out": "NO", "name": "普通字符串"},
            {"in": "A1b1a\n", "out": "YES", "name": "字母数字混合"},
        ],
        "reference": (
            "#include <ctype.h>\n#include <stdio.h>\n#include <string.h>\n"
            "int main(void){char s[1005];if(!fgets(s,sizeof(s),stdin))return 0;"
            "int n=(int)strlen(s);while(n>0&&(s[n-1]=='\\n'||s[n-1]=='\\r'))n--;"
            "int ok=1;for(int i=0,j=n-1;i<j;i++,j--)"
            "if(tolower((unsigned char)s[i])!=tolower((unsigned char)s[j])){ok=0;break;}"
            "printf(ok?\"YES\\n\":\"NO\\n\");return 0;}\n"
        ),
    },
    {
        "id": "array-stats",
        "title": "数组最大值与平均值",
        "difficulty": "中等",
        "tags": ["数组", "循环", "浮点数"],
        "desc": "读入 n 个整数，输出其中的最大值和平均值。平均值保留两位小数。",
        "input_desc": "第一行一个整数 n（1 ≤ n ≤ 1000）；第二行 n 个整数，绝对值不超过 10^4。",
        "output_desc": "一行输出最大值和平均值，中间用一个空格分隔。",
        "samples": [{"in": "4\n1 2 3 10\n", "out": "10 4.00\n"}],
        "tests": [
            {"in": "4\n1 2 3 10\n", "out": "10 4.00", "name": "样例"},
            {"in": "3\n-5 -2 -9\n", "out": "-2 -5.33", "name": "负数"},
            {"in": "1\n7\n", "out": "7 7.00", "name": "单个元素"},
        ],
        "reference": (
            "#include <stdio.h>\n"
            "int main(void){int n,x,mx;long long sum=0;scanf(\"%d\",&n);"
            "scanf(\"%d\",&mx);sum=mx;for(int i=1;i<n;i++){scanf(\"%d\",&x);"
            "if(x>mx)mx=x;sum+=x;}printf(\"%d %.2f\\n\",mx,(double)sum/n);return 0;}\n"
        ),
    },
    {
        "id": "sort-bubble",
        "title": "冒泡排序",
        "difficulty": "中等",
        "tags": ["数组", "排序"],
        "desc": "使用冒泡排序将 n 个整数从小到大排列并输出。",
        "input_desc": "第一行一个整数 n（1 ≤ n ≤ 1000）；第二行 n 个整数。",
        "output_desc": "一行输出升序排列后的整数，用单个空格分隔。",
        "samples": [{"in": "5\n3 1 4 1 5\n", "out": "1 1 3 4 5\n"}],
        "tests": [
            {"in": "5\n3 1 4 1 5\n", "out": "1 1 3 4 5", "name": "样例"},
            {"in": "1\n9\n", "out": "9", "name": "单个元素"},
            {"in": "4\n-2 0 -2 8\n", "out": "-2 -2 0 8", "name": "重复与负数"},
        ],
        "reference": (
            "#include <stdio.h>\n"
            "int main(void){int a[1005],n;scanf(\"%d\",&n);"
            "for(int i=0;i<n;i++)scanf(\"%d\",&a[i]);"
            "for(int i=0;i<n-1;i++)for(int j=0;j<n-1-i;j++)if(a[j]>a[j+1])"
            "{int t=a[j];a[j]=a[j+1];a[j+1]=t;}"
            "for(int i=0;i<n;i++){if(i)putchar(' ');printf(\"%d\",a[i]);}"
            "putchar('\\n');return 0;}\n"
        ),
    },
]

PROBLEM_MAP = {p["id"]: p for p in PROBLEMS}


def list_problems() -> List[Dict[str, Any]]:
    return [
        {
            "id": p["id"], "title": p["title"], "difficulty": p["difficulty"],
            "tags": p["tags"], "tests": len(p["tests"]),
            "sample": p["samples"][0],
        }
        for p in PROBLEMS
    ]


def get_problem(problem_id: str) -> Dict[str, Any] | None:
    p = PROBLEM_MAP.get(problem_id)
    if not p:
        return None
    return {k: v for k, v in p.items() if k != "tests"} | {"test_count": len(p["tests"])}
