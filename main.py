import argparse
import sys
import asyncio
from loguru import logger

from src.config import Config
from src.core.companion import Companion
from src.core.personality import Personality, RoleType
from src.api.server import start_server
from src.services.wechat_service import WeChatMessage, MessageType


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

            mood = companion.get_mood_status()
            if mood.get('willingness_to_speak', 0.5) < 0.25:
                print(f"  [{companion.name}心情不太好，不太想说话]")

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
  /mood           - 查看当前心情状态
  /weather        - 查看当前天气信息
  /events         - 查看最近事件记忆（含心情标记和感受）
  /events-mood <心情标签> - 按心情筛选事件
  /events-feeling <感受标签> - 按感受筛选事件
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
  /subtitle       - 开关字幕（默认关闭）
  /voice          - 查看语音状态
  /speak <文本>   - 让角色用语音说出指定文本
  /listen         - 听你说话并转为文字
  /voice-chat     - 进入语音对话模式
  /wechat         - 查看微信接入状态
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
    elif cmd == "mood":
        mood = companion.get_mood_status()
        print(f"\n{'='*50}")
        print("  当前心情状态")
        print(f"{'='*50}")
        print(f"  心情标签: {mood.get('label', '未知')}")
        print(f"  愉悦度:   {mood.get('valence', 0):.2f}  ({'😊 愉悦' if mood.get('valence', 0) > 0.6 else '😔 低落' if mood.get('valence', 0) < 0.4 else '😐 中性'})")
        print(f"  唤醒度:   {mood.get('arousal', 0):.2f}  ({'⚡ 精力充沛' if mood.get('arousal', 0) > 0.6 else '😴 困倦慵懒' if mood.get('arousal', 0) < 0.4 else '🙂 平稳'})")
        print(f"  说话意愿: {mood.get('willingness_to_speak', 0):.2f}")
        style = companion.mood_engine.conversation_style_modifier
        if style:
            print(f"\n  心情对对话的影响:")
            for s in style.split(';'):
                if s.strip():
                    print(f"    · {s.strip()}")
        moods = mood.get('mood_snapshots', [])
        if moods:
            print(f"\n  最近心情变化 ({min(5, len(moods))}条):")
            for snap in moods[-5:]:
                label = snap.get('label', '?')
                trend = snap.get('trend', '')
                trend_symbol = '↑' if trend == 'up' else '↓' if trend == 'down' else '→'
                print(f"    {trend_symbol} {label} (愉悦:{snap.get('valence', 0):.2f}, 唤醒:{snap.get('arousal', 0):.2f})")
        print()
    elif cmd == "weather":
        weather = companion.get_weather_info()
        if weather.get('available'):
            print(f"\n{'='*50}")
            print("  当前位置与天气")
            print(f"{'='*50}")
            print(f"  城市: {weather.get('city', '未知')} ({weather.get('region', '')})")
            print(f"  天气: {weather.get('condition', '未知')}")
            print(f"  温度: {weather.get('temperature', 0)}°C (体感 {weather.get('feels_like', 0)}°C)")
            print(f"  湿度: {weather.get('humidity', 0)}%")
            print(f"  描述: {weather.get('description', '')}")
            print()
        else:
            print(f"\n天气信息不可用：{weather.get('message', '请检查网络连接')}\n")
    elif cmd == "events":
        events = companion.brain.get_recent_events(10)
        if not events:
            print("\n暂无事件记忆。\n")
        else:
            print(f"\n{'='*50}")
            print(f"  最近事件记忆 ({len(events)}条)")
            print(f"{'='*50}")
            for i, evt in enumerate(events, 1):
                summary = evt.get('summary', evt.get('content', ''))[:80]
                mt = evt.get('mood_tag', {})
                ft = evt.get('feeling', {})
                mood_emoji = '😊' if mt.get('valence', 0.5) > 0.55 else '😔' if mt.get('valence', 0.5) < 0.45 else '😐'
                print(f"\n  [{i}] {mood_emoji} {mt.get('mood_label', '?')}")
                print(f"      {summary}")
                if mt.get('weather_condition'):
                    print(f"      天气: {mt['weather_condition']}")
                if ft and ft.get('feeling_label'):
                    print(f"      感受: {ft['feeling_label']} ({ft.get('intensity', 0):.1f})")
                    if ft.get('description'):
                        print(f"      {ft['description'][:80]}")
            print()
    elif cmd == "events-mood":
        if not arg:
            print("用法: /events-mood <心情标签>  (如: 开心, 低落, 愤怒)")
            return
        events = companion.brain.get_events_by_mood(arg, 10)
        if not events:
            print(f"\n没有心情标签为'{arg}'的事件。\n")
        else:
            print(f"\n{'='*50}")
            print(f"  心情为'{arg}'的事件 ({len(events)}条)")
            print(f"{'='*50}")
            for i, evt in enumerate(events, 1):
                summary = evt.get('summary', evt.get('content', ''))[:80]
                print(f"  [{i}] {summary}")
            print()
    elif cmd == "events-feeling":
        if not arg:
            print("用法: /events-feeling <感受标签>  (如: joy, sadness, gratitude)")
            return
        events = companion.brain.get_events_by_feeling(arg, 10)
        if not events:
            print(f"\n没有感受标签为'{arg}'的事件。\n")
        else:
            print(f"\n{'='*50}")
            print(f"  感受为'{arg}'的事件 ({len(events)}条)")
            print(f"{'='*50}")
            for i, evt in enumerate(events, 1):
                summary = evt.get('summary', evt.get('content', ''))[:80]
                ft = evt.get('feeling', {})
                print(f"  [{i}] {summary}")
                if ft.get('description'):
                    print(f"       感受: {ft['description'][:80]}")
            print()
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
    elif cmd == "subtitle":
        enabled = companion.toggle_subtitle()
        status = "开启" if enabled else "关闭"
        print(f"字幕已{status}")
    elif cmd == "voice":
        print(f"\n{'='*50}")
        print(f"  语音状态")
        print(f"{'='*50}")
        voice = companion.get_voice_status()
        print(f"  TTS后端: {voice['tts_backend']}")
        print(f"  TTS声音: {voice['tts_voice']}")
        print(f"  STT后端: {voice['stt_backend']}")
        print(f"  STT模型: {voice['stt_model']}")
        print(f"  字幕: {'开启' if voice['subtitle_enabled'] else '关闭'}")
        print()
    elif cmd == "speak":
        if not arg:
            print("请提供要说的话，例如: /speak 你好呀")
            return
        print(f"\n{companion.name} 正在说话...")
        companion.speak_sync(arg)
        print("播放完毕。")
    elif cmd == "listen":
        print("正在听你说话...")
        text = companion.listen_sync(timeout=5)
        if text:
            print(f"识别结果: {text}")
        else:
            print("没有识别到语音。")
    elif cmd == "voice-chat":
        print(f"\n{'='*50}")
        print(f"  语音对话模式（按 Ctrl+C 退出）")
        print(f"{'='*50}\n")
        try:
            while True:
                print("正在听...")
                result = companion.voice_chat_sync(timeout=8)
                if result.get("user_text"):
                    print(f"你说: {result['user_text']}")
                if result.get("response"):
                    print(f"{companion.name}: {result['response']}")
                    if result.get("subtitle_lines"):
                        for sl in result["subtitle_lines"]:
                            emo_tag = f" [{sl['emotion']}]" if sl['emotion'] else ""
                            print(f"  [字幕{emo_tag}] {sl['text']}")
        except KeyboardInterrupt:
            print("\n语音对话结束。")
    elif cmd == "wechat":
        status = companion.get_wechat_status()
        print(f"\n{'='*50}")
        print(f"  微信接入状态")
        print(f"{'='*50}")
        print(f"  后端: {status.get('backend', '未配置')}")
        print(f"  运行中: {'是' if status.get('is_running') else '否'}")
        print(f"  自动回复: {'是' if status.get('auto_reply') else '否'}")
        features = status.get('features', {})
        print(f"  语音转文字: {'是' if features.get('voice_to_text') else '否'}")
        print(f"  文字转语音: {'是' if features.get('text_to_voice') else '否'}")
        print(f"  消息队列: {status.get('message_queue_size', 0)} 条")
        print()
    else:
        print(f"未知命令: {cmd}，输入 /help 查看可用命令")


def voice_mode(companion: Companion):
    logger.info(f"Starting voice mode with {companion.name}")
    print(f"\n{'='*60}")
    print(f"  语音对话模式 - {companion.name} ({companion.role_type.value})")
    print(f"  说话即可与{companion.name}对话")
    print(f"  字幕: {'开启' if companion.tts_service.subtitle.enabled else '关闭（输入 /subtitle 开启）'}")
    print(f"  按 Ctrl+C 退出")
    print(f"{'='*60}\n")

    while True:
        try:
            print("正在听...")
            result = companion.voice_chat_sync(timeout=8)

            if not result.get("user_text"):
                continue

            user_text = result["user_text"]
            response = result.get("response", "")

            if user_text.lower() in ['退出', 'exit', 'quit']:
                companion.save()
                print("再见！记忆已保存。")
                break

            if not response:
                continue

            print(f"你说: {user_text}")
            print(f"{companion.name}: {response}")

            if result.get("subtitle_lines"):
                for sl in result["subtitle_lines"]:
                    emo_tag = f" [{sl['emotion']}]" if sl['emotion'] else ""
                    print(f"  [字幕{emo_tag}] {sl['text']}")

            emotion = companion.get_emotion_state()
            if emotion.get("dominant_emotion"):
                print(f"  [{companion.name}的情感: {emotion['dominant_emotion']}]")

            print()

        except KeyboardInterrupt:
            print("\n再见！")
            companion.save()
            break
        except Exception as e:
            logger.error(f"Error: {e}")
            print(f"抱歉，出现了一些问题：{e}")


def wechat_mode(companion: Companion):
    logger.info(f"Starting WeChat mode with {companion.name}")
    print(f"\n{'='*60}")
    print(f"  微信接入模式 - {companion.name}")
    print(f"  角色将通过微信与用户互动")
    print(f"{'='*60}\n")

    async def _run():
        await companion.start_wechat()

    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        print("\n正在停止微信接入...")
        asyncio.run(companion.stop_wechat())
        companion.save()
        print("微信接入已停止，记忆已保存。")


def main():
    parser = argparse.ArgumentParser(description="Virtual Companion - 类人脑虚拟陪伴伙伴")
    parser.add_argument('--mode', choices=['interactive', 'voice', 'server', 'wechat'],
                       default='interactive',
                       help='运行模式: interactive(文字交互) / voice(语音对话) / server(API服务器) / wechat(微信接入)')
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
            'ai': ai_config,
            'attachment_style': companion_config.get('attachment_style', 'secure'),
            'tts': config.get('tts', {}),
            'stt': config.get('stt', {}),
            'wechat': config.get('wechat', {}),
            'voice': config.get('voice', {}),
        }
    )

    if args.mode == 'interactive':
        interactive_mode(companion)
    elif args.mode == 'voice':
        voice_mode(companion)
    elif args.mode == 'server':
        server_config = config.get('server', {})
        host = server_config.get('host', '0.0.0.0')
        port = server_config.get('port', 8000)
        logger.info(f"Starting API server on {host}:{port}")
        start_server(host=host, port=port)
    elif args.mode == 'wechat':
        wechat_mode(companion)


if __name__ == "__main__":
    main()