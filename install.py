"""Preview by default. Only manage explicit harold-machine skill links."""
import argparse
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inventory(root):
    result = {}
    for pattern in ('using-harold-machine/SKILL.md', '0*-*/harold-*/SKILL.md'):
        for entry in root.glob(pattern):
            name = entry.parent.name
            require(entry.resolve() == entry and entry.is_file() and name not in result
                    and f'name: {name}' in entry.read_text().splitlines(), f'入口不匹配或重复：{entry}')
            result[name] = entry.parent
    require(result, f'没有找到技能：{root}')
    return result


def package():
    data = json.loads((ROOT / 'manifest.json').read_text())
    require(all(Path(name).name == name and name.startswith('harold-')
                for name in data['renamed_from']), '改名清单有误')
    for rel, digest in data['files'].items():
        file = ROOT / rel
        require(file.is_relative_to(ROOT) and file.resolve() == file and file.is_file()
                and hashlib.sha256(file.read_bytes()).hexdigest() == digest, f'文件缺失或已更改：{rel}')
    folders = [f for values in data['groups'].values() for f in values]
    current = inventory(ROOT)
    require(set(current.values()) == {ROOT / f for f in folders} and len(current) == len(folders),
            '实际入口与分发清单不一致')
    return data, current


def link_at(path):
    if path.is_symlink():
        return os.readlink(path)
    require(not path.exists(), f'同名文件或目录：{path}')
    return None


def plan(args, data, current):
    aliases = data['renamed_from']
    groups = data['groups']
    want = set(args.add)
    if args.previous_root:
        require(not args.profile, '升级时沿用原选择，另加的入口用 --add 指定')
        old = inventory(args.previous_root)
        require(args.previous_root != ROOT, '新旧目录必须不同')
    else:
        old = current
        if args.profile == 'all':
            want.update(current)
        elif args.profile != 'custom':
            want.update(Path(p).name for p in groups['entry'] + groups['core'])

    # Reject an unrelated target before changing any member of the collection.
    prior = {}
    for name in sorted(set(current) | set(aliases) | set(old)):
        dest = link_at(args.links / name)
        if dest is None:
            continue
        require(name in old and (args.links / dest).resolve() == old[name],
                f'核对链接来源或指定 --previous-root：{name}')
        prior[name] = dest
    require(not args.previous_root or prior, '找不到指向旧版的链接')
    require((args.profile != 'custom' or want) and want <= current.keys(), '缺少有效的选装名称')
    want.update(aliases.get(n, n) for n in prior)
    require(want <= current.keys(), f'无法迁移：{sorted(want - current.keys())}')
    changes = []
    for name in sorted(want | prior.keys()):
        after = str(current[name]) if name in want else None
        if prior.get(name) != after:
            changes.append(dict(name=name, before=prior.get(name), after=after))
    return dict(root=str(ROOT), links=str(args.links), enabled=sorted(want), changes=changes)


def restore(args, current, aliases):
    require(not args.profile and not args.add and not args.previous_root, '回退时只需指定回执和技能目录')
    saved = json.loads(args.rollback.read_text())
    require(saved['root'] == str(ROOT) and saved['links'] == str(args.links), '回执与安装位置不符')
    for name in set(current) | set(aliases):
        dest = link_at(args.links / name)
        if name in saved['enabled']:
            require(dest and name in current and (args.links / dest).resolve() == current[name],
                    f'入口已变化：{name}')
        else:
            require(dest is None, '入口集合有变，请按时间逆序回退')
    changes = []
    for c in reversed(saved['changes']):
        name = c['name']
        require(name in current or name in aliases, '回执中的入口不属于此集合')
        target = args.links / name
        require(c['after'] == (str(current[name]) if name in current else None)
                and link_at(target) == c['after'], f'入口已变化：{name}')
        if c['before'] is not None:
            origin = (args.links / c['before']).resolve()
            require(origin.name == name and (origin / 'SKILL.md').is_file(), f'旧入口不可用：{name}')
        changes.append(dict(name=name, before=c['after'], after=c['before']))
    return dict(root=str(ROOT), links=str(args.links), changes=changes)


def replace(link, before, after):
    require(link_at(link) == before, f'链接发生变化：{link}')
    if before is not None:
        link.unlink()
    if after is not None:
        try:
            link.symlink_to(after, target_is_directory=True)
        except OSError:
            if before is not None and not os.path.lexists(link):
                link.symlink_to(before, target_is_directory=True)
            raise


def apply(links, changes):
    applied = []
    try:
        for c in changes:
            replace(links / c['name'], c['before'], c['after'])
            applied.append(c)
    except (OSError, ValueError):
        for c in reversed(applied):
            replace(links / c['name'], c['after'], c['before'])
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--links', type=Path, required=True, help='已有的客户端技能目录')
    p.add_argument('--profile', choices=('core', 'all', 'custom'))
    p.add_argument('--add', action='append', default=[], help='附加技能名，可重复')
    p.add_argument('--previous-root', type=Path)
    p.add_argument('--rollback', type=Path)
    p.add_argument('--receipt', type=Path)
    p.add_argument('--apply', action='store_true', help='执行预演结果')
    args = p.parse_args()
    args.links = args.links.resolve()
    if args.previous_root:
        args.previous_root = args.previous_root.resolve()
    require(args.links.is_dir() and not args.links.is_relative_to(ROOT),
            '请指定分发仓外已有的客户端技能目录')
    if args.receipt:
        require(not args.rollback and not any(args.receipt.resolve().is_relative_to(p)
                for p in (ROOT, args.links, args.previous_root) if p), '回执请另存到安装目录与分发仓外')
    if args.previous_root:
        require(not args.links.is_relative_to(args.previous_root), '客户端技能目录不能放在旧分发仓内')
    data, current = package()
    result = (restore(args, current, data['renamed_from']) if args.rollback
              else plan(args, data, current))
    if args.apply and result['changes']:
        if not args.rollback:
            require(args.receipt, '执行前请用 --receipt 指定新回执文件')
            with args.receipt.open('x', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
        apply(args.links, result['changes'])
    print(json.dumps(dict(result, preview=not args.apply), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(str(exc))
