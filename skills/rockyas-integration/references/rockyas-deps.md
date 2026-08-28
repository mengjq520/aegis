# Rockyas Gradle Dependency Block

向模块 `build.gradle` 的 `dependencies` 块中插入以下 9 个 Rockyas 依赖：

```groovy
    // T202607091847-3 Rockyas支持
    implementation ('com.rockyas:rams-spring-boot-starter:2.1.7.RELEASE') {
        exclude group: '*', module: '*'
    }
    implementation ('com.rockyas:rams-spring-boot-websocket-starter:2.1.7.RELEASE') {
        exclude group: '*', module: '*'
    }
    implementation 'com.rockyas.rms.embed:ras-embed-core:10.2'
    implementation 'com.rockyas.rms.embed:ras-embed-el:10.2'
    implementation 'com.rockyas.rms.embed:ras-embed-websocket:10.2'
    implementation 'com.rockyas.rms.embed:ras-util:10.2'
    implementation 'com.rockyas.rms.embed:ecj:4.20'
    implementation 'com.rockyas.rms.embed:ras-dbcp:10.2'
    implementation 'com.rockyas.rms.embed:ras-embed-jasper:10.2'
```

## 放置位置

在 `dependencies` 块末尾、其他业务依赖之后插入。若模块已有 TongWeb/BES 兼容依赖，插入在其后。

## 依赖范围选择

- 若模块其他类似中间件依赖（TongWeb、BES）使用 `api`，则用 `api`
- 若模块约定为 `implementation`（如 compare），则用 `implementation`
- 遵循各模块现有风格，不在各模块间统一
