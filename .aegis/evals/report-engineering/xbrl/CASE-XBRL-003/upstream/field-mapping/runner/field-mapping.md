# Field Mapping — CASE-XBRL-003 (MAP-U3-001)

## Mappings (5)

| ID | Target | Source | Status |
|----|--------|--------|--------|
| B3-MAP-6843-CHAPTER | tuplePid=6843 章节明细 | txbrl_instance_detail (assumption) | confirmed w/ unknown |
| B3-MAP-PREV-PERIOD-INSTANCE | 上期实例 | txbrl_instancebase (assumption) | confirmed w/ unknown |
| B3-MAP-GRADE-SEGMENT | gradeSegment 配对 | InstanceDirectoryDto.gradeSegment | confirmed |
| B3-MAP-UI-PARAM | fundCostCalculationInherited | InstancebaseDto (assumption) | confirmed w/ unknown |
| B3-MAP-DIRECTORY-PAIRING | 五字段配对键 | InstanceDirectoryDto | confirmed |

## Boundaries

- 无 Java Class/Method 映射
- 无 SQL 输出
- 未读取 Impact Golden / final patch
