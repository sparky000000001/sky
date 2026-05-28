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
  /help          - 显示此帮助
  /save          - 保存记忆
  /load          - 加载记忆
  /think <内容>  - 让角色独立思考
  /observe <内容> - 让角色观察世界
  /reflect <主题> - 让角色回忆过去
  /emotion       - 查看当前情感状态
  /memory        - 查看记忆系统状态
  /brain         - 查看完整大脑状态
  /consolidate   - 手动触发记忆巩固(模拟睡眠)
  /forget        - 触发主动遗忘修剪
  /focus <主题>  - 设置注意力焦点
  /clear         - 清屏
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