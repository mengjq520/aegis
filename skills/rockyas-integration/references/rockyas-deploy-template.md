# Deploy 模板 Rockyas 分支

在 `deploy/template/application.properties` 中有两处插入。

## 插入 1：排除 Rockyas 自动配置（webtype 条件块之前）

```velocity
#if("$!{xbrl_localize.xbrl_web_type}" != "rockyas")
spring.autoconfigure.exclude=com.rockyas.boot.autoconfigure.web.servlet.ServletWebServerFactoryAutoConfiguration
#end
```

非 Rockyas 环境排除自动配置，避免 `ServletWebServerFactoryAutoConfiguration` 与默认 Tomcat 冲突。

## 插入 2：Rockyas license 分支（webtype 条件块内部）

在现有 webtype Velocity 条件块中找到 **最后一个** `#elseif` 分支之后、对应 `#end` 之前插入。

```velocity
#elseif("$!{xbrl_localize.xbrl_web_type}" == "rockyas")
server.ras.licensePath= ${workspace}/ras.xml
```

## 完整示例

### 示例：有 TongWeb + BES 的模块

```velocity
#if("$!{xbrl_localize.xbrl_web_type}" != "rockyas")              <-- 插入 1
spring.autoconfigure.exclude=com.rockyas.boot.autoconfigure.web.servlet.ServletWebServerFactoryAutoConfiguration
#end

#if($!{xbrl_localize.xbrl_web_type.length()}>0)
webtype=${xbrl_localize.xbrl_web_type}
#if("$!{xbrl_localize.xbrl_web_type}" == "tongWeb")
server.tongweb.license.path=${workspace}/license.dat
#elseif("$!{xbrl_localize.xbrl_web_type}" == "bes")
bes.license: ${workspace}/
#elseif("$!{xbrl_localize.xbrl_web_type}" == "rockyas")         <-- 插入 2
server.ras.licensePath= ${workspace}/ras.xml
#end
#else
webtype=tomcat
#end
```

### 示例：无现有中间件分支的模块

```velocity
#if("$!{xbrl_localize.xbrl_web_type}" != "rockyas")              <-- 插入 1
spring.autoconfigure.exclude=com.rockyas.boot.autoconfigure.web.servlet.ServletWebServerFactoryAutoConfiguration
#end

#if($!{xbrl_localize.xbrl_web_type.length()}>0)
webtype=${xbrl_localize.xbrl_web_type}
#if("$!{xbrl_localize.xbrl_web_type}" == "rockyas")             <-- 插入 2
server.ras.licensePath= ${workspace}/ras.xml
#end
#else
webtype=tomcat
#end
```
