# 常见漏洞模式（Java / Web）

差异审查的漏洞模式速查。配合 [methodology.md](methodology.md) 使用；每个模式聚焦「在 diff 里怎么查」「删 / 加了什么」，而非泛泛的代码风险介绍。

本清单按 XBRL 实际栈（Spring + MyBatis + Druid + JRES + 大量 XML 处理）挑选，覆盖 OWASP Top 10 中与业务相关的项 + XBRL 特化的 XML 面。不追求穷尽 Java 安全百科。

---

## SQL 注入

**模式：** MyBatis `${}` 拼接、JDBC `Statement` 字符串拼接、order by / group by / limit 无法预编译的动态 SQL。

**检测：**
```bash
git diff <range> | grep -E '\$\{|Statement|createStatement|order by|orderBy'
git diff <range> | grep -E 'SELECT|WHERE' | grep -E '\+'
```

**示例：**
```diff
- <select id="listByCond" resultType="Map">
-     SELECT * FROM t_report WHERE 1=1
-     <if test="reportType != null">
-         AND report_type = #{reportType}
-     </if>
- </select>
+ <select id="listByCond" resultType="Map">
+     SELECT * FROM t_report WHERE 1=1
+     <if test="reportType != null">
+         AND report_type = ${reportType}
+     </if>
+ </select>
```

**风险：** `#{}` 预编译占位符被改成 `${}` 字符串拼接，`reportType` 可控时可直接注入，绕过权限过滤拉取全量报表数据。

---

## XXE（XML 外部实体注入）

**模式：** `DocumentBuilder` / `SAXParser` / `XMLReader` / `Validator` 未禁用外部实体与 DTD。XBRL 是财务报告（大量 XML 解析），这是高危特化面。

**检测：**
```bash
git diff <range> | grep -E 'DocumentBuilderFactory|SAXParserFactory|XMLReader|Unmarshaller'
git diff <range> | grep -E 'setFeature|setExpandEntityReferences|disallow-doctype' | grep '^-'
```

**示例：**
```diff
  DocumentBuilderFactory factory = DocumentBuilderFactory.newInstance();
  // 旧版禁用了外部实体
- factory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
- factory.setFeature("http://xml.org/sax/features/external-general-entities", false);
- factory.setFeature("http://xml.org/sax/features/external-parameter-entities", false);
  DocumentBuilder builder = factory.newDocumentBuilder();
  Document doc = builder.parse(inputStream);
```

**风险：** 移除 XXE 防护后，解析外部不可信 XML 可读取本地文件（`file://`）、发起 SSRF、或造成 DoS（实体膨胀）。XBRL 实例文档来自外部报送方，风险最高。

---

## 反序列化

**模式：** `ObjectInputStream.readObject` 未过滤来源；Fastjson / Jackson 不安全反序列化（`autoType` 开启）；RMI / JNDI 反序列化入口。

**检测：**
```bash
git diff <range> | grep -E 'readObject|ObjectInputStream|parseObject|readValue|autoType|JNDI|lookup'
```

**示例：**
```diff
- // 旧版：白名单过滤反序列化来源
- ObjectInputStream ois = new ObjectInputStream(new ValidatingInputStream(in));
+ ObjectInputStream ois = new ObjectInputStream(in);
  Object obj = ois.readObject();
```

**风险：** 移除来源白名单后，攻击者构造恶意序列化字节流可触发 gadget 链，实现 RCE。常见入口是缓存反序列化、RPC 参数、或用户上传的对象文件。

---

## SSRF

**模式：** `HttpClient` / `HttpURLConnection` / `RestTemplate` / `OkHttp` 的请求 URL 用户可控，未校验协议与内网地址。

**检测：**
```bash
git diff <range> | grep -E 'HttpClient|HttpURLConnection|RestTemplate|OkHttpClient|URL\(|new URL|\.execute\('
git diff <range> | grep -E 'isInnerIp|internalHost|白名单|校验.*url' | grep '^-'
```

**示例：**
```diff
  String url = request.getParameter("callbackUrl");
- if (!isAllowedUrl(url)) {
-     throw new IllegalArgumentException("非法回调地址");
- }
  CloseableHttpResponse resp = httpClient.execute(new HttpGet(url));
```

**风险：** 移除 URL 校验后，攻击者让服务端请求内网地址（`http://127.0.0.1:8080/admin`、云元数据 `169.254.169.254`），探测内网、打内部接口。

---

## 越权（IDOR / 垂直越权）

**模式：** 查询条件删除用户/机构维度过滤；接口删除角色校验；对象引用未校验归属。

**检测：**
```bash
git diff <range> | grep -E 'getUserId|getOrgId|user_id|org_id|tenant_id|@PreAuthorize|@RequiresPermissions|hasRole' | grep '^-'
```

**示例：**
```diff
  public ReportDetail getReport(String reportId) {
-     String orgId = SecurityContext.getCurrentOrgId();
-     return mapper.selectByIdAndOrg(reportId, orgId);
+     return mapper.selectById(reportId);
  }
```

**风险：** 删掉机构维度过滤后，任意登录用户可通过遍历 `reportId` 越权查看其他机构的报告，构成水平越权（IDOR）。

---

## 认证绕过

**模式：** 登录校验 / token 校验 / 拦截器放行规则被删弱；白名单路径范围扩大。

**检测：**
```bash
git diff <range> | grep -E 'excludePathPatterns|addPathPatterns|@NoAuth|permitAll|anonymous|filter|interceptor|verifyToken|checkToken' | grep '^-'
```

**示例：**
```diff
  registry.addInterceptor(authInterceptor)
          .addPathPatterns("/**")
-         .excludePathPatterns("/login", "/health");
+         .excludePathPatterns("/login", "/health", "/report/**");
```

**风险：** 拦截器放行范围扩大（如把 `/report/**` 加入白名单），导致受保护接口可未认证访问。

---

## 敏感信息泄露

**模式：** 日志打印密码 / token / 密钥；异常堆栈或 SQL 直接回显给前端。

**检测：**
```bash
git diff <range> | grep -E 'log\.(info|debug|warn).*password|token|secret|pwd|printStackTrace|getMessage\(\)' | grep '^+'
```

**示例：**
```diff
+ log.info("用户登录，账号={}，密码={}，token={}", username, password, token);
```

**风险：** 日志新增打印明文密码 / token，日志落盘后被泄露即账号被盗；异常 `getMessage()` 回显可能暴露 SQL 结构、文件路径等内部信息。

---

## 路径穿越

**模式：** 文件上传 / 下载 / 读取时用户可控文件名未过滤 `../`、未归一化路径。

**检测：**
```bash
git diff <range> | grep -E 'getOriginalFilename|new File|FileInputStream|Paths\.get|download|upload' | grep '^+'
git diff <range> | grep -E 'normalize|getCanonicalPath|\.\.|黑名单.*filename' | grep '^-'
```

**示例：**
```diff
  String filename = request.getParameter("filename");
- filename = Paths.get(filename).getFileName().toString(); // 去掉路径部分
  File file = new File(baseDir, filename);
```

**风险：** 移除文件名归一化后，`filename=../../etc/passwd` 或 `..\..\config.properties` 可越出 `baseDir`，读取 / 覆盖任意文件。

---

## 弱加密 / 硬编码密钥

**模式：** 硬编码密钥 / IV；密码用 MD5 / SHA1 / DES / ECB 模式；密钥写入代码或配置文件并提交。

**检测：**
```bash
git diff <range> | grep -E 'MD5|SHA-?1|DES|ECB|AES/ECB|private static final String.*(KEY|SECRET|PASSWORD)' | grep '^+'
git diff <range> | grep -E 'MessageDigest|Cipher\.getInstance' | grep '^+'
```

**示例：**
```diff
+ private static final String AES_KEY = "2020081720200817";
+ String enc = encrypt(password, AES_KEY);  // ECB 模式 + 硬编码密钥
```

**风险：** 硬编码密钥提交进仓库即视为泄露；ECB / DES 可被已知明文攻击或暴力破解。密码存储应使用 bcrypt / PBKDF2 等加盐慢哈希。

---

## 命令注入

**模式：** `Runtime.exec` / `ProcessBuilder` 拼接用户输入；`Runtime.exec(String)` 未用数组形式传参。

**检测：**
```bash
git diff <range> | grep -E 'Runtime\.getRuntime\(\)\.exec|ProcessBuilder|\.exec\(' | grep '^+'
```

**示例：**
```diff
  String filename = request.getParameter("filename");
+ Runtime.getRuntime().exec("convert " + filename + " out.png");
```

**风险：** `exec` 参数用字符串拼接用户输入时，可通过 `; cat /etc/passwd`、`&&`、管道符注入系统命令，读取或破坏系统文件。

---

## Quick Detection Commands

**查找删除的安全校验：**
```bash
git diff <range> | grep '^-' | grep -E 'setFeature|isAllowed|校验|白名单|excludePathPatterns|org_id|user_id|@PreAuthorize|require|check'
```

**查找新增的外部调用 / 危险 API：**
```bash
git diff <range> | grep '^+' | grep -E 'HttpClient|RestTemplate|\.exec\(|readObject|parseObject|DocumentBuilder|SAXParser'
```

**查找权限修饰 / 拦截器变更：**
```bash
git diff <range> | grep -E '@PreAuthorize|@RequiresPermissions|excludePathPatterns|addPathPatterns|public|private|protected'
```

**查找硬编码密钥 / 弱算法：**
```bash
git diff <range> | grep '^+' | grep -E 'MD5|DES|ECB|KEY|SECRET|PASSWORD|MessageDigest'
```

---

**详细分析流程见 [methodology.md](methodology.md)**  
**构建攻击场景见 [adversarial.md](adversarial.md)**
