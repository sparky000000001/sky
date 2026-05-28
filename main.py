import argparse
import sys
from loguru import logger

from src.config import Config
from src.core.companion import Companion
from src.core.personality import Personality, RoleType
from src.api.server import start_server


def setup_logging(debug: bool = False):
    logger.remove()
    level = "DEBUG" if debug else "INFO"
    logger.add(sys.stderr, level=level)
    logger.add("logs/companion_{time}.log", rotation="1 day", retention="7 days", level=level)


def interactive_mode(companion: Companion):
    logger.info(f"Starting interactive mode with {companion.name}")
    print(f"\n{'='*60}")
    print(f"  虚拟陪伴伙伴 - {companion.name} ({companion.role_type.value})")
    print(f"  类人脑记忆系统 (海马体+新皮层+前额叶+杏仁核+基底神经节)")
    print(f"  输入 '/help' 查看命令，'quit' 或 'exit' 退出")
    print(f"{'='*60}\n")

    while True:
        try:
            user_input = input("你: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ['quit', 'exit']:
                companion.save()
                print("再见！记忆已保存。")
                break

            if user_input.startswith('/'):
                _handle_command(user_input, companion)
                continue

            response = companion.chat(user_input)
            print(f"\n{companion.name}: {response}\n")

            emotion = companion.get_emotion_state()
            if emotion.get('dominant_emotion'):
                print(f"  [{companion.name}的情感: {emotion['dominant_emotion']}]")

        except KeyboardInterrupt:
            print("\n再见！")
            companion.save()
            break
        except Exception as e:
            logger.error(f"Error: {e}")
            print(f"抱歉，出现了一些问题：{e}")


def _handle_command(command: str, companion: Companion):
    parts = command[1:].split(maxsplit=1)
    cmd = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else ""

    if cmd == "help":
        print("""
可用命令：
  /help           - 显示此帮助
  /save           - 保存记忆和角色画像
  /load           - 加载记忆和角色画像
  /think <内容>   - 让角色独立思考
  /observe <内容> - 让角色观察世界
  /reflect <主题> - 让角色回忆过去
  /emotion        - 查看当前情感状态
  /memory         - 查看记忆系统状态
  /brain          - 查看完整大脑状态
  /profile        - 查看完整角色画像
  /profile-evolve - 查看角色画像演化历史
  /profile-set <属性路径> <新值> - 手动更新角色属性
  /profile-lock <属性路径> - 锁定属性，禁止自动演化
  /profile-unlock <属性路径> - 解锁属性，允许自动演化
  /self-reflect   - 强制触发角色自我反思（自动调整角色设定）
  /consolidate    - 手动触发记忆巩固(模拟睡眠)
  /forget         - 触发主动遗忘修剪
  /focus <主题>   - 设置注意力焦点
  /clear          - 清屏
""")
    elif cmd == "save":
        companion.save()
        print("记忆已保存！")
    elif cmd == "load":
        result = companion.load()
        print("记忆已加载！" if result else "未找到保存的记忆。")
    elif cmd == "think":
        if not arg:
            print("请提供思考内容，例如: /think 今天的天空很蓝")
            return
        print(f"\n{companion.name} 在思考...")
        thought = companion.think(arg)
        print(f"\n{companion.name}的内心: {thought}\n")
    elif cmd == "observe":
        if not arg:
            print("请提供观察内容，例如: /observe 窗外下雨了")
            return
        print(f"\n{companion.name} 在观察...")
        response = companion.observe(arg)
        print(f"\n{companion.name}: {response}\n")
    elif cmd == "reflect":
        if not arg:
            print("请提供回忆主题，例如: /reflect 我们第一次见面")
            return
        print(f"\n{companion.name} 在回忆...")
        response = companion.reflect_on_past(arg)
        print(f"\n{companion.name}: {response}\n")
    elif cmd == "emotion":
        state = companion.get_emotion_state()
        print("\n当前情感状态:")
        for emo_name, emo_data in state.get('active_emotions', {}).items():
            bar = "█" * int(emo_data['intensity'] * 10) + "░" * (10 - int(emo_data['intensity'] * 10))
            print(f"  {emo_name}: {bar} ({emo_data['intensity']:.2f})")
        print(f"  主导情感: {state.get('dominant_emotion', '无')}")
        print(f"  情绪水平: {state.get('mood_level', 0):.2f}")
    elif cmd == "memory":
        stats = companion.brain.get_full_stats()
        print("\n记忆系统状态:")
        s = stats.get('synaptic', {})
        print(f"  突触矩阵: {s.get('total_synapses', 0)} 连接, "
              f"平均强度 {s.get('avg_strength', 0):.3f}")
        h = stats.get('hippocampus', {})
        print(f"  海马体: {h.get('total_indices', 0)} 情景索引")
        n = stats.get('neocortex', {})
        print(f"  新皮层: {n.get('total_traces', 0)} 痕迹")
        p = stats.get('prefrontal', {})
        print(f"  前额叶: {p.get('working_memory_size', 0)}/{p.get('working_memory_capacity', 9)} 工作记忆")
        a = stats.get('amygdala', {})
        print(f"  杏仁核: {a.get('tagged_memories', 0)} 情绪标记, "
              f"{a.get('flashbulb_memories', 0)} 闪光灯记忆")
        print(f"  消息总数: {stats.get('message_count', 0)}")
    elif cmd == "brain":
        stats = companion.brain.get_full_stats()
        print(f"\n{'='*50}")
        print("  完整大脑状态")
        print(f"{'='*50}")
        for region, data in stats.items():
            print(f"\n  [{region}]")
            if isinstance(data, dict):
                for k, v in data.items():
                    if isinstance(v, float):
                        print(f"    {k}: {v:.3f}")
                    else:
                        print(f"    {k}: {v}")
    elif cmd == "consolidate":
        print("正在模拟睡眠记忆巩固...")
        companion.brain.consolidate()
        print("记忆巩固完成！")
    elif cmd == "forget":
        print("正在执行主动遗忘修剪...")
        companion.brain.prune_weak_memories()
        print("修剪完成！")
    elif cmd == "focus":
        if not arg:
            print("请提供焦点主题，例如: /focus 机器学习")
            return
        companion.brain.set_focus(arg, 0.9)
        print(f"注意力已聚焦于: {arg}")
    elif cmd == "profile":
        profile = companion.get_profile()
        print(f"\n{'='*50}")
        print(f"  角色画像 - {companion.name}")
        print(f"{'='*50}")
        print(f"  昵称: {profile.get('nickname', '未设置')}")
        print(f"  性别: {profile.get('gender', '未设置')}")
        print(f"  年龄感: {profile.get('age_perception', '未设置')}")

        voice = profile.get('voice', {})
        if voice.get('timbre') or voice.get('style'):
            print(f"\n  [声音]")
            if voice.get('timbre'):
                print(f"    音色: {voice['timbre']}")
            if voice.get('speed'):
                print(f"    语速: {voice['speed']}")
            if voice.get('style'):
                print(f"    风格: {voice['style']}")
            if voice.get('catchphrases'):
                print(f"    口头禅: {', '.join(voice['catchphrases'])}")

        prefs = profile.get('preferences', {})
        has_prefs = any(prefs.get(k) for k in ['likes', 'dislikes', 'hobbies', 'quirks'])
        if has_prefs:
            print(f"\n  [偏好习惯]")
            if prefs.get('likes'):
                print(f"    喜欢: {', '.join(prefs['likes'])}")
            if prefs.get('dislikes'):
                print(f"    不喜欢: {', '.join(prefs['dislikes'])}")
            if prefs.get('hobbies'):
                print(f"    爱好: {', '.join(prefs['hobbies'])}")
            if prefs.get('quirks'):
                print(f"    小习惯: {', '.join(prefs['quirks'])}")

        vu = profile.get('view_of_user', {})
        if vu.get('perceived_name') or vu.get('role_label'):
            print(f"\n  [对'我'的看法]")
            if vu.get('perceived_name'):
                print(f"    称呼你为: {vu['perceived_name']}")
            if vu.get('role_label'):
                print(f"    身份定位: {vu['role_label']}")
            if vu.get('description'):
                print(f"    对你的看法: {vu['description']}")
            print(f"    亲密度: {vu.get('closeness', 0):.1f}  信任度: {vu.get('trust', 0):.1f}  尊重度: {vu.get('respect', 0):.1f}")

        rel = profile.get('relationship')
        if rel:
            print(f"\n  [相互关系]")
            if rel.get('type'):
                print(f"    类型: {rel['type']}")
            if rel.get('duration'):
                print(f"    时长: {rel['duration']}")
            if rel.get('dynamics'):
                print(f"    模式: {rel['dynamics']}")
            if rel.get('boundaries'):
                print(f"    边界: {rel['boundaries']}")
            if rel.get('intimacy_level'):
                print(f"    亲密程度: {rel['intimacy_level']:.1f}/1.0")
            if rel.get('shared_experiences'):
                print(f"    共同经历: {'; '.join(rel['shared_experiences'])}")

        if profile.get('additional_settings'):
            print(f"\n  [补充设定]")
            print(f"    {profile['additional_settings']}")

        if profile.get('self_description'):
            print(f"\n  [自我认知]")
            print(f"    {profile['self_description']}")

        locked = companion.get_locked_fields()
        if locked:
            print(f"\n  锁定字段: {', '.join(locked)}")
        evolution_len = profile.get('evolution_history_length', 0)
        if evolution_len > 0:
            print(f"\n  已发生 {evolution_len} 次角色演化")
        print()

    elif cmd == "profile-evolve":
        summary = companion.get_profile_evolution()
        print(f"\n角色画像演化轨迹:\n{summary}\n")

    elif cmd == "profile-set":
        if not arg:
            print("用法: /profile-set <属性路径> <新值>")
            print("示例: /profile-set view_of_user.closeness 0.8")
            print("示例: /profile-set nickname 小明")
            print("示例: /profile-set preferences.likes 咖啡,阅读")
            return
        parts = arg.split(maxsplit=1)
        if len(parts) < 2:
            print("请提供属性路径和新值")
            return
        attr_path = parts[0]
        new_value = parts[1]

        if attr_path.endswith('closeness') or attr_path.endswith('trust') or \
           attr_path.endswith('respect') or attr_path.endswith('intimacy_level'):
            try:
                new_value = float(new_value)
            except ValueError:
                print("该属性需要数字值（0.0-1.0）")
                return

        if companion.update_profile_field(attr_path, new_value, "用户手动设定"):
            print(f"已更新: {attr_path} = {new_value}")
            companion.save()
        else:
            print(f"更新失败（属性不存在或已被锁定）")

    elif cmd == "profile-lock":
        if not arg:
            print("用法: /profile-lock <属性路径>")
            print("示例: /profile-lock voice.timbre")
            return
        companion.lock_profile_field(arg)
        print(f"已锁定属性: {arg}（将不会被自动演化）")

    elif cmd == "profile-unlock":
        if not arg:
            print("用法: /profile-unlock <属性路径>")
            print("示例: /profile-unlock view_of_user.closeness")
            return
        companion.unlock_profile_field(arg)
        print(f"已解锁属性: {arg}（允许自动演化）")

    elif cmd == "self-reflect":
        print(f"\n{companion.name} 正在反思自己的角色设定...")
        reflection = companion.self_reflect_on_profile()
        print(f"\n{companion.name}的反思: {reflection}\n")
        companion.save()
        print("角色画像已保存。")

    elif cmd == "clear":
        import os
        os.system('cls' if os.name == 'nt' else 'clear')
    else:
        print(f"未知命令: {cmd}，输入 /help 查看可用命令")


def main():
    parser = argparse.ArgumentParser(description="Virtual Companion - 类人脑虚拟陪伴伙伴")
    parser.add_argument('--mode', choices=['interactive', 'server'],
                       default='interactive',
                       help='运行模式: interactive(交互) 或 server(API服务器)')
    parser.add_argument('--config', default='config.yaml', help='配置文件路径')
    parser.add_argument('--name', default='小伴', help='角色名称')
    parser.add_argument('--role', choices=['friend', 'partner', 'lover', 'family'],
                       default='friend', help='角色类型')
    parser.add_argument('--debug', action='store_true', help='调试模式')

    args = parser.parse_args()

    setup_logging(args.debug)

    config = Config(args.config)

    companion_config = config.get('companion', {})
    emotion_config = companion_config.get('emotion', {})
    memory_config = config.get('memory', {})
    ai_config = config.get('ai', {})
    profile_config = companion_config.get('character_profile', {})

    personality_data = companion_config.get('personality', {})
    personality = Personality(**personality_data)

    try:
        role_type = RoleType(args.role)
    except ValueError:
        role_type = RoleType.FRIEND

    companion = Companion(
        name=args.name,
        role_type=role_type,
        personality=personality,
        config={
            'emotion_intensity': emotion_config.get('intensity', 0.7),
            'decay_rate': emotion_config.get('decay_rate', 0.1),
            'memory_path': memory_config.get('storage_path', 'data/memories'),
            'max_history': memory_config.get('max_history', 1000),
            'profile_path': memory_config.get('storage_path', 'data/profiles'),
            'character_profile': profile_config,
            'ai': ai_config
        }
    )

    if args.mode == 'interactive':
        interactive_mode(companion)
    elif args.mode == 'server':
        server_config = config.get('server', {})
        host = server_config.get('host', '0.0.0.0')
        port = server_config.get('port', 8000)
        logger.info(f"Starting API server on {host}:{port}")
        start_server(host=host, port=port)


if __name__ == "__main__":
    main()