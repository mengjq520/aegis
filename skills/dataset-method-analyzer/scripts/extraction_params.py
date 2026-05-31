#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统参数提取脚本
功能：从Java代码、XML配置文件中提取系统参数的使用情况

工作流程：
1. 调用query_param_codes.py获取参数代码前缀列表
2. 在Java代码中搜索参数使用（包括@Func注解的方法）
3. 在XML配置文件中搜索参数引用
4. 输出结构化的JSON结果

输出格式：
{
    "param_code": "BU_REP_XBRL_JJJYRLX",
    "locations": [
        {
            "file_path": "path/to/file.java",
            "line_number": 123,
            "method_name": "someMethod",
            "location_type": "direct_call|enum_call|method_call|xml",
            "code_snippet": "..."
        }
    ]
}
"""

import re
import json
import sys
from pathlib import Path
from typing import List, Dict, Set, Optional, Tuple
from collections import defaultdict
import subprocess


class SystemParamExtractor:
    """系统参数提取器"""
    
    def __init__(self, project_root: Optional[str] = None):
        """
        初始化提取器
        
        Args:
            project_root: 项目根目录，默认为脚本所在目录的上级目录的上级目录
        """
        if project_root is None:
            script_dir = Path(__file__).parent
            # 从.cursor/skills/dataset-method-analyzer/scripts 到项目根目录
            # scripts -> dataset-method-analyzer -> skills -> .cursor -> 项目根目录
            project_root = script_dir.parent.parent.parent.parent
        self.project_root = Path(project_root)
        self.script_dir = Path(__file__).parent
        
        # 有效的参数前缀（从query_param_codes.py获取）
        self.param_prefixes: List[str] = []
        
        # 存储提取结果：param_code -> List[LocationInfo]
        self.extracted_params: Dict[str, List[Dict]] = defaultdict(list)
        
        # 系统参数API调用模式
        self.api_patterns = [
            # systemParamAPI.getSystemParam(fundId, "PARAM_CODE")
            r'systemParamAPI\.getSystemParam\s*\(\s*[^,]+,\s*["\']([^"\']+)["\']',
            # systemParamAPI.getSystemParam(BigDecimal.ZERO, "PARAM_CODE")
            r'systemParamAPI\.getSystemParam\s*\(\s*BigDecimal\.ZERO\s*,\s*["\']([^"\']+)["\']',
            # systemParamAPI.getSystemParamValue("PARAM_CODE")
            r'systemParamAPI\.getSystemParamValue\s*\(\s*["\']([^"\']+)["\']',
            # systemParamAPI.getSystemParamMouldMap(fundId, paramList) - 需要特殊处理
        ]
        
        # 枚举调用模式：SystemParamEnum.XXX.getId()
        self.enum_pattern = r'SystemParamEnum\.([A-Z_][A-Z0-9_]*)\.getId\(\)'
        
        # @Func注解模式
        self.func_pattern = r'@Func\s*\([^)]*name\s*=\s*["\']([^"\']+)["\']'
        
    def get_param_prefixes(self) -> List[str]:
        """
        调用query_param_codes.py获取参数代码前缀列表
        
        Returns:
            参数代码前缀列表
        """
        try:
            query_script = self.script_dir / "query_param_codes.py"
            result = subprocess.run(
                [sys.executable, str(query_script)],
                capture_output=True,
                text=True,
                cwd=str(self.script_dir)
            )
            
            if result.returncode != 0:
                print(f"警告：query_param_codes.py执行失败: {result.stderr}", file=sys.stderr)
                # 使用默认前缀列表
                return [
                    "BU_REP_X", "SYS_XBRL", "XBRL_CHA",
                    "PTSZ_SFJ", "PTSZ_JGH", "JCSZ_GTK",
                    "JYQS_YHJ", "JYQS_JYS"
                ]
            
            # 从输出中提取参数前缀（跳过标题行）
            prefixes = []
            for line in result.stdout.split('\n'):
                line = line.strip()
                # 匹配格式：  1. BU_REP_X
                match = re.search(r'\d+\.\s+([A-Z_]+)', line)
                if match:
                    prefixes.append(match.group(1))
            
            return prefixes if prefixes else [
                "BU_REP_X", "SYS_XBRL", "XBRL_CHA",
                "PTSZ_SFJ", "PTSZ_JGH", "JCSZ_GTK",
                "JYQS_YHJ", "JYQS_JYS"
            ]
            
        except Exception as e:
            print(f"警告：获取参数前缀失败: {e}，使用默认前缀列表", file=sys.stderr)
            return [
                "BU_REP_X", "SYS_XBRL", "XBRL_CHA",
                "PTSZ_SFJ", "PTSZ_JGH", "JCSZ_GTK",
                "JYQS_YHJ", "JYQS_JYS"
            ]
    
    def matches_param_prefix(self, param_code: str) -> bool:
        """
        检查参数代码是否匹配有效前缀
        
        Args:
            param_code: 参数代码
            
        Returns:
            是否匹配
        """
        if not param_code:
            return False
        
        # 排除的前缀
        excluded_prefixes = ["KHDM", "DJXT", "JJSFFJ"]
        for excluded in excluded_prefixes:
            if param_code.startswith(excluded):
                return False
        
        # 检查是否匹配有效前缀
        for prefix in self.param_prefixes:
            if param_code.startswith(prefix):
                return True
        
        return False
    
    def extract_method_info(self, file_path: Path, content: str, line_num: int) -> Dict:
        """
        提取方法信息（包括@Func注解）
        
        Args:
            file_path: 文件路径
            content: 文件内容
            line_num: 当前行号（1-based）
            
        Returns:
            方法信息字典
        """
        lines = content.split('\n')
        method_info = {
            "method_name": None,
            "func_name": None,
            "class_name": None
        }
        
        # 查找类定义（在整个文件中查找，取最接近的）
        class_name = None
        for i in range(line_num - 1, -1, -1):
            if i < len(lines):
                class_match = re.search(r'class\s+(\w+)', lines[i])
                if class_match:
                    class_name = class_match.group(1)
                    break
        method_info["class_name"] = class_name
        
        # 从当前行向上查找方法定义（最多向上查找200行）
        start_idx = max(0, line_num - 200)
        func_name_found = None
        
        # 查找@Func注解
        for i in range(start_idx, line_num):
            if i >= len(lines):
                break
            line = lines[i]
            func_match = re.search(self.func_pattern, line)
            if func_match:
                func_name_found = func_match.group(1)
                break
        
        method_info["func_name"] = func_name_found
        
        # 查找方法定义：从当前行向上查找，找到方法定义的结束部分：) {
        # 然后向上查找方法定义的开始，提取方法名
        method_name_found = None
        
        # Java关键字（不能作为方法名）
        java_keywords = {
            'if', 'for', 'while', 'switch', 'catch', 'try', 'else', 'return', 'new', 
            'this', 'super', 'class', 'interface', 'enum', 'extends', 'implements',
            'public', 'private', 'protected', 'static', 'final', 'abstract', 'void',
            'int', 'long', 'float', 'double', 'boolean', 'char', 'byte', 'short',
            'null', 'true', 'false', 'break', 'continue', 'default', 'case', 'throw',
            'throws', 'import', 'package', 'instanceof', 'synchronized', 'volatile',
            'transient', 'native', 'strictfp', 'do', 'goto', 'const'
        }
        
        # 从当前行向上查找方法定义
        # 方法定义特征：访问修饰符 + 返回类型 + 方法名 + 参数列表 + {
        for i in range(line_num - 1, start_idx - 1, -1):
            if i >= len(lines):
                continue
            
            line = lines[i].rstrip()
            
            # 跳过空行和注释
            if not line or line.strip().startswith('//') or (line.strip().startswith('*') and not line.strip().startswith('**')):
                continue
            
            # 检查是否是方法定义的结束：) { 或下一行是 {
            is_method_end = False
            method_end_line_idx = i
            
            # 检查当前行是否包含 ) 和 {
            if ')' in line and '{' in line:
                is_method_end = True
            # 或者当前行包含 )，下一行包含 {
            elif ')' in line and i + 1 < len(lines) and '{' in lines[i + 1]:
                is_method_end = True
                method_end_line_idx = i + 1
            
            if is_method_end:
                # 找到可能的方法定义结束，向上查找方法定义的开始（最多向上30行）
                method_lines = []
                for j in range(method_end_line_idx, max(method_end_line_idx - 30, start_idx - 1), -1):
                    if j < 0 or j >= len(lines):
                        break
                    method_lines.insert(0, lines[j].rstrip())
                
                # 合并方法定义的文本
                method_text = '\n'.join(method_lines)
                
                # 检查是否包含访问修饰符（确保这是方法定义而不是方法调用）
                has_access_modifier = bool(re.search(r'(?:public|protected|private)', method_text))
                has_override = bool(re.search(r'@Override', method_text))
                
                if has_access_modifier or has_override:
                    # 提取方法名
                    # 模式1: public/protected/private [static] [final] [abstract] 返回类型 方法名(
                    pattern1 = r'(?:public|protected|private)\s+(?:static\s+)?(?:final\s+)?(?:abstract\s+)?(?:[\w<>\[\]\.\s,]+?)\s+(\w+)\s*\('
                    # 修复：使用finditer获取所有匹配，选择最后一个（最接近参数使用位置的方法）
                    matches1 = list(re.finditer(pattern1, method_text))
                    if matches1:
                        match1 = matches1[-1]  # 选择最后一个匹配
                        potential_name = match1.group(1)
                        if potential_name not in java_keywords and re.match(r'^[a-zA-Z_$][a-zA-Z0-9_$]*$', potential_name):
                            method_name_found = potential_name
                            break
                    
                    # 模式2: @Override public 返回类型 方法名(
                    if not method_name_found:
                        pattern2 = r'@Override\s+(?:public|protected|private)\s+(?:static\s+)?(?:[\w<>\[\]\.\s,]+?)\s+(\w+)\s*\('
                        match2 = re.search(pattern2, method_text)
                        if match2:
                            potential_name = match2.group(1)
                            if potential_name not in java_keywords and re.match(r'^[a-zA-Z_$][a-zA-Z0-9_$]*$', potential_name):
                                method_name_found = potential_name
                                break
                    
                    # 模式3: 查找所有 标识符( 的模式，找到最后一个符合方法名特征的
                    if not method_name_found:
                        pattern3 = r'(\w+)\s*\('
                        matches = list(re.finditer(pattern3, method_text))
                        if matches:
                            # 从后向前查找，找到第一个不是关键字的标识符
                            for match in reversed(matches):
                                potential_name = match.group(1)
                                if (potential_name not in java_keywords and 
                                    re.match(r'^[a-zA-Z_$][a-zA-Z0-9_$]*$', potential_name) and
                                    len(potential_name) > 2):  # 方法名通常至少3个字符
                                    # 检查前面是否有返回类型的特征
                                    start_pos = match.start()
                                    before_match = method_text[max(0, start_pos - 100):start_pos]
                                    # 如果前面有类型特征（大写开头或void等），这可能是方法名
                                    if re.search(r'(?:^|\s)(?:[A-Z][\w<>\[\]\.]*|void|int|long|float|double|boolean|char|byte|short)\s+$', before_match):
                                        method_name_found = potential_name
                                        break
                            if method_name_found:
                                break
                
                if method_name_found:
                    break
            
            # 如果遇到类定义，停止查找（已经超出当前方法范围）
            if re.search(r'^\s*(?:public|protected|private)?\s*class\s+\w+', line):
                break
        
        method_info["method_name"] = method_name_found
        
        return method_info
    
    def find_constant_definitions(self, file_path: Path) -> Dict[str, str]:
        """
        查找常量定义，建立常量名到参数代码的映射
        模式：public static final String CONSTANT_NAME = "PARAM_CODE";
        
        Args:
            file_path: Java文件路径
            
        Returns:
            常量名 -> 参数代码 的映射字典
        """
        constant_map = {}
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception as e:
            return constant_map
        
        # 匹配模式：public static final String CONSTANT_NAME = "PARAM_CODE";
        pattern = r'public\s+static\s+final\s+String\s+([A-Z_][A-Z0-9_]*)\s*=\s*["\']([^"\']+)["\']\s*;'
        for match in re.finditer(pattern, content):
            constant_name = match.group(1)
            param_code = match.group(2)
            # 只记录匹配参数前缀的常量
            if self.matches_param_prefix(param_code):
                constant_map[constant_name] = param_code
        
        return constant_map
    
    def scan_java_file(self, file_path: Path, enum_map: Optional[Dict[str, str]] = None) -> List[Dict]:
        """
        扫描Java文件，提取系统参数使用
        
        Args:
            file_path: Java文件路径
            enum_map: 枚举名到参数代码的映射（可选）
            
        Returns:
            提取到的参数使用信息列表
        """
        results = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                lines = content.split('\n')
        except Exception as e:
            print(f"警告：无法读取文件 {file_path}: {e}", file=sys.stderr)
            return results
        
        # 提取当前文件中的常量定义
        constant_map = self.find_constant_definitions(file_path)
        
        # 1. 搜索直接字符串调用
        for pattern in self.api_patterns:
            for match in re.finditer(pattern, content):
                param_code = match.group(1)
                if self.matches_param_prefix(param_code):
                    line_num = content[:match.start()].count('\n') + 1
                    line_content = lines[line_num - 1] if line_num <= len(lines) else ""
                    
                    method_info = self.extract_method_info(file_path, content, line_num)
                    
                    results.append({
                        "param_code": param_code,
                        "file_path": str(file_path.relative_to(self.project_root)),
                        "line_number": line_num,
                        "method_name": method_info["method_name"],
                        "func_name": method_info["func_name"],
                        "class_name": method_info["class_name"],
                        "location_type": "direct_call",
                        "code_snippet": line_content.strip()[:200]  # 限制长度
                    })
        
        # 2. 搜索枚举调用：SystemParamEnum.XXX.getId()
        for match in re.finditer(self.enum_pattern, content):
            enum_name = match.group(1)
            line_num = content[:match.start()].count('\n') + 1
            line_content = lines[line_num - 1] if line_num <= len(lines) else ""
            
            # 查找包含此枚举调用的完整语句
            start_pos = match.start()
            end_pos = match.end()
            # 向前查找systemParamAPI调用
            context_start = max(0, start_pos - 200)
            context = content[context_start:end_pos + 50]
            
            if 'systemParamAPI' in context:
                method_info = self.extract_method_info(file_path, content, line_num)
                
                # 优先使用枚举映射
                param_code = None
                if enum_map and enum_name in enum_map:
                    param_code = enum_map[enum_name]
                else:
                    # 尝试从枚举名推断参数代码
                    # 枚举名通常是参数代码的一部分，如 BU_REP_XBRL_JJJYRLX
                    if self.matches_param_prefix(enum_name):
                        param_code = enum_name
                    else:
                        # 如果枚举名不完整，尝试添加前缀
                        for prefix in self.param_prefixes:
                            if enum_name.startswith(prefix.replace('_', '')):
                                param_code = enum_name
                                break
                            elif prefix in enum_name:
                                param_code = enum_name
                                break
                
                if param_code and self.matches_param_prefix(param_code):
                    results.append({
                        "param_code": param_code,
                        "file_path": str(file_path.relative_to(self.project_root)),
                        "line_number": line_num,
                        "method_name": method_info["method_name"],
                        "func_name": method_info["func_name"],
                        "class_name": method_info["class_name"],
                        "location_type": "enum_call",
                        "enum_name": enum_name,
                        "code_snippet": line_content.strip()[:200]
                    })
        
        # 3. 搜索常量引用：getParamValue(fundId, CONSTANT_NAME) 或 systemParamAPI.getSystemParam(fundId, CONSTANT_NAME)
        # 匹配模式：getParamValue(..., CONSTANT_NAME) 或 systemParamAPI.getSystemParam(..., CONSTANT_NAME)
        constant_ref_patterns = [
            r'(?:getParamValue|systemParamAPI\.getSystemParam)\s*\([^,]+,\s*([A-Z_][A-Z0-9_]*)',
            r'this\.getParamValue\s*\([^,]+,\s*([A-Z_][A-Z0-9_]*)',
        ]
        
        for pattern in constant_ref_patterns:
            for match in re.finditer(pattern, content):
                constant_name = match.group(1)
                # 检查是否是已知的常量
                if constant_name in constant_map:
                    param_code = constant_map[constant_name]
                    line_num = content[:match.start()].count('\n') + 1
                    line_content = lines[line_num - 1] if line_num <= len(lines) else ""
                    
                    method_info = self.extract_method_info(file_path, content, line_num)
                    
                    # 避免重复添加（如果已经通过字符串字面量提取过）
                    is_duplicate = False
                    for existing in results:
                        if (existing.get("param_code") == param_code and 
                            existing.get("line_number") == line_num and
                            existing.get("method_name") == method_info["method_name"]):
                            is_duplicate = True
                            break
                    
                    if not is_duplicate:
                        results.append({
                            "param_code": param_code,
                            "file_path": str(file_path.relative_to(self.project_root)),
                            "line_number": line_num,
                            "method_name": method_info["method_name"],
                            "func_name": method_info["func_name"],
                            "class_name": method_info["class_name"],
                            "location_type": "constant_ref",
                            "constant_name": constant_name,
                            "code_snippet": line_content.strip()[:200]
                        })
        
        return results
    
    def scan_xml_file(self, file_path: Path) -> List[Dict]:
        """
        扫描XML文件，提取系统参数引用
        
        Args:
            file_path: XML文件路径
            
        Returns:
            提取到的参数使用信息列表
        """
        results = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                lines = content.split('\n')
        except Exception as e:
            print(f"警告：无法读取文件 {file_path}: {e}", file=sys.stderr)
            return results
        
        # 在XML中搜索参数代码（通常在SQL语句或配置中）
        # 模式：参数代码可能出现在字符串字面量中
        for prefix in self.param_prefixes:
            # 搜索模式：'PARAM_CODE' 或 "PARAM_CODE" 或 #{paramCode}
            pattern = rf'["\']({re.escape(prefix)}[A-Z0-9_]*)["\']'
            for match in re.finditer(pattern, content):
                param_code = match.group(1)
                if self.matches_param_prefix(param_code):
                    line_num = content[:match.start()].count('\n') + 1
                    line_content = lines[line_num - 1] if line_num <= len(lines) else ""
                    
                    results.append({
                        "param_code": param_code,
                        "file_path": str(file_path.relative_to(self.project_root)),
                        "line_number": line_num,
                        "method_name": None,
                        "func_name": None,
                        "class_name": None,
                        "location_type": "xml",
                        "code_snippet": line_content.strip()[:200]
                    })
        
        return results
    
    def find_enum_definitions(self) -> Dict[str, str]:
        """
        查找SystemParamEnum枚举定义，建立枚举名到参数代码的映射
        
        Returns:
            枚举名 -> 参数代码 的映射字典
        """
        enum_map = {}
        
        # 搜索枚举文件
        enum_files = list(self.project_root.rglob("**/SystemParamEnum.java"))
        
        for enum_file in enum_files:
            try:
                with open(enum_file, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                
                # 查找枚举常量定义：ENUM_NAME("PARAM_CODE")
                pattern = r'([A-Z_][A-Z0-9_]*)\s*\(\s*["\']([^"\']+)["\']'
                for match in re.finditer(pattern, content):
                    enum_name = match.group(1)
                    param_code = match.group(2)
                    if self.matches_param_prefix(param_code):
                        enum_map[enum_name] = param_code
                
            except Exception as e:
                print(f"警告：无法读取枚举文件 {enum_file}: {e}", file=sys.stderr)
        
        return enum_map
    
    def extract_all(self) -> Dict[str, List[Dict]]:
        """
        提取所有系统参数使用情况
        
        Returns:
            参数字典：param_code -> List[LocationInfo]
        """
        print("正在获取参数代码前缀...")
        self.param_prefixes = self.get_param_prefixes()
        print(f"找到 {len(self.param_prefixes)} 个参数前缀: {', '.join(self.param_prefixes)}")
        
        print("\n正在查找枚举定义...")
        enum_map = self.find_enum_definitions()
        print(f"找到 {len(enum_map)} 个枚举定义")
        
        print("\n正在扫描Java文件...")
        java_files = list(self.project_root.rglob("**/*.java"))
        java_files = [f for f in java_files if 'target' not in str(f) and '.git' not in str(f)]
        print(f"找到 {len(java_files)} 个Java文件")
        
        for idx, java_file in enumerate(java_files, 1):
            if idx % 100 == 0:
                print(f"  已处理 {idx}/{len(java_files)} 个文件...")
            
            results = self.scan_java_file(java_file, enum_map)
            for result in results:
                self.extracted_params[result["param_code"]].append(result)
        
        print("\n正在扫描XML文件...")
        xml_files = list(self.project_root.rglob("**/*.xml"))
        xml_files = [f for f in xml_files if 'target' not in str(f) and '.git' not in str(f)]
        print(f"找到 {len(xml_files)} 个XML文件")
        
        for idx, xml_file in enumerate(xml_files, 1):
            if idx % 50 == 0:
                print(f"  已处理 {idx}/{len(xml_files)} 个文件...")
            
            results = self.scan_xml_file(xml_file)
            for result in results:
                self.extracted_params[result["param_code"]].append(result)
        
        # 枚举映射已在scan_java_file中使用，这里不需要额外处理
        return dict(self.extracted_params)
    
    def save_results(self, output_file: Optional[str] = None):
        """
        保存提取结果到JSON文件
        
        Args:
            output_file: 输出文件路径，默认为脚本目录下的extracted_params.json
        """
        if output_file is None:
            output_file = self.script_dir.parent / "output" / "extracted_params.json"
        
        results = self.extract_all()
        
        # 转换为列表格式，便于查看
        output_data = {
            "summary": {
                "total_params": len(results),
                "total_locations": sum(len(locs) for locs in results.values()),
                "param_prefixes": self.param_prefixes
            },
            "params": []
        }
        
        for param_code, locations in sorted(results.items()):
            output_data["params"].append({
                "param_code": param_code,
                "usage_count": len(locations),
                "locations": locations
            })
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        
        print(f"\n✅ 提取完成！结果已保存到: {output_file}")
        print(f"   共找到 {len(results)} 个参数，{sum(len(locs) for locs in results.values())} 处使用")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='系统参数提取脚本')
    parser.add_argument(
        '--project-root',
        type=str,
        help='项目根目录（默认自动检测）'
    )
    parser.add_argument(
        '--output',
        type=str,
        help='输出JSON文件路径（默认：extracted_params.json）'
    )
    
    args = parser.parse_args()
    
    extractor = SystemParamExtractor(project_root=args.project_root)
    extractor.save_results(output_file=args.output)


if __name__ == "__main__":
    main()
