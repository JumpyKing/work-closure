"""Seal independent planning records in order. Only the conductor writes them."""
import argparse
import hashlib
import json
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def field(record, key):
    value = record.get(key)
    require(isinstance(value, str) and value.strip(), f"缺少有效字段 {key}")
    return value.strip()


def validate(folder, step, expected=None):
    digest = hashlib.sha256()
    authors = {}
    contexts = {}
    major = False

    def read(name):
        raw = (folder / name).read_bytes()
        digest.update(name.encode() + b':' + hashlib.sha256(raw).digest())
        return raw.decode('utf-8')

    def seal(stage):
        value = digest.hexdigest()
        path = folder / (stage + '.sha256')
        if step == stage and not path.exists():
            with path.open('x', encoding='ascii') as out:
                out.write(value + '\n')
        require(path.read_text().strip() == value, f'{stage} 基准已改变，禁止复用')
        return value

    def record(role):
        item = json.loads(read(role + '.json'))
        require(isinstance(item, dict), role + ' 必须是对象')
        for key in ('vendor', 'model', 'context', 'text'):
            field(item, key)
        return item

    def identity(item, key):
        return field(item, key).casefold()

    def author(role):
        item = record(role)
        for other in authors.values():
            for key in ('vendor', 'model', 'context'):
                require(identity(item, key) != identity(other, key), role + ' 重复 ' + key)
            require(field(item, 'text') != field(other, 'text'), '独立稿重复')
        claim_context(role, item)
        authors[role] = item

    def claim_context(role, item):
        owner = contexts.setdefault(identity(item, 'context'), role)
        require(owner == role, '串用上下文')

    def review(role, name):
        item = record(name)
        for key in ('vendor', 'model'):
            require(identity(item, key) == identity(authors[role], key), name + ' 审查者不符')
        claim_context(role, item)
        return item

    require(read('brief.md').strip(), '需求为空')
    author('A')
    author('B')
    pair = seal('pair')
    if step == 'pair':
        return pair
    for role, target in [('A', 'B'), ('B', 'A')]:
        item = review(role, role + '-on-' + target)
        require(field(item, 'pair') == pair, '互审对象版本错误')
        require(type(item.get('major')) is bool, '必须显式标注 major')
        major |= item['major']
    cross = seal('cross')
    if step == 'cross':
        return cross + (' blind' if major else ' decide')
    if major:
        author('C')
        blind = seal('blind')
        if step == 'blind':
            return blind
        verdict = review('C', 'verdict')
        require(field(verdict, 'blind') == blind, '裁决缺少对应独立稿')
    else:
        require(step != 'blind', '无需第三方')
    decision = json.loads(read('decision.json'))
    require(isinstance(decision, dict) and decision.get('resolved') is True, '分歧未闭合')
    require(field(decision, 'cross') == cross, '决议引用了其他互审')
    for key in ('disposition', 'plan', 'checks'):
        field(decision, key)
    final = seal('decide')
    if step == 'verify':
        require(expected == final, '与检查点摘要不符')
    return final


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('step', choices=['pair', 'cross', 'blind', 'decide', 'verify'])
    parser.add_argument('--expected')
    args = parser.parse_args()
    try:
        print(validate(args.folder, args.step, args.expected))
    except (OSError, ValueError) as exc:
        parser.exit(1, f'规划未通过：{exc}\n')
