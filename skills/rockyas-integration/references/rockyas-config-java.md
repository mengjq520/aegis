# RockyasConfig.java 模板

根据模块包路径替换 `{PACKAGE}` 占位符后写入文件。

文件路径：`{MODULE_PATH}/src/main/java/{PACKAGE_DIR}/config/RockyasConfig.java`

```java
package {PACKAGE};

import com.rockyas.boot.web.embedded.rms.RasServletWebServerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnClass;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.web.servlet.server.ServletWebServerFactory;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class RockyasConfig {

    @Bean
    @ConditionalOnClass(ServletWebServerFactory.class)
    @ConditionalOnProperty(name = "webtype", havingValue = "rockyas")
    public ServletWebServerFactory servletContainerRockyas() {
        System.setProperty("ras.util.scan.StandardJarScanFilter.jarsToSkip", "*.jar");
        return new RasServletWebServerFactory();
    }
}
```

> **为什么用 @Bean 显式创建**：Rockyas 和 Spring Boot 的 `ServletWebServerFactoryAutoConfiguration` 都是 `@AutoConfigureOrder(Integer.MIN_VALUE)`，处理顺序不确定。当 Tomcat 先于 Rockyas 处理时，Rockyas 的 `@ConditionalOnMissingBean(ServletWebServerFactory.class)` 永不满足，导致无法启动。`@Bean` 显式创建可绕过此排序问题。

## 包名规则

| 模块                  | 包名                             |
| --------------------- | -------------------------------- |
| xbrl-etl              | `com.hundsun.xbrl.etl.config`    |
| xbrl-systemmanagement | `com.hundsun.xbrl.config`        |
| xbrl-reportsubmission | `com.hundsun.xbrl.submit.config` |

新模块按相同模式推断：`com.hundsun.xbrl.{module}.config`，systemmanagement 是例外直接用 `com.hundsun.xbrl.config`。
