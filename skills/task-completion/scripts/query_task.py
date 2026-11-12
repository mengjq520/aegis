#!/usr/bin/env python3
"""Read task records through MCP without business writes."""
import argparse
import json
import sys
from pathlib import Path
from submit_workload import McpClient, WorkloadError, load_mcp_settings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir', type=Path, default=Path.cwd())
    parser.add_argument('--tool', choices=('get_task_info', 'get_task_list'), required=True)
    parser.add_argument('--arguments', required=True, help='JSON object using the actual tool schema')
    args = parser.parse_args(argv)
    try:
        arguments = json.loads(args.arguments)
        if not isinstance(arguments, dict):
            raise ValueError('arguments must be an object')
        url, headers = load_mcp_settings(args.project_dir.resolve())
        result = McpClient(url, headers).call_tool(args.tool, arguments)
    except (ValueError, WorkloadError) as exc:
        print(str(exc), file=sys.stderr)
        return getattr(exc, 'code', 2)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if isinstance(result, dict) and str(result.get('code')) == '200' else 5


if __name__ == '__main__':
    raise SystemExit(main())
