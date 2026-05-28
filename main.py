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
    print(f"\n{'='*50}")
    print(f"虚拟陪伴伙伴 - {companion.name} ({companion.role_type.value})")
    print(f"输入 'quit' 或 'exit' 退出，输入 'save' 保存对话")
    print(f"{'='*50}\n")
    
    while True:
        try:
            user_input = input("你: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in ['quit', 'exit']:
                print("再见！")
                break
            
            if user_input.lower() == 'save':
                companion.save()
                print("对话已保存！")
                continue
            
            response = companion.chat(user_input)
            print(f"\n{companion.name}: {response}\n")
            
            emotion = companion.get_emotion_state()
            if emotion.get('dominant_emotion'):
                print(f"[{companion.name}的情感: {emotion['dominant_emotion']}]")
        
        except KeyboardInterrupt:
            print("\n再见！")
            break
        except Exception as e:
            logger.error(f"Error: {e}")
            print(f"抱歉，出现了一些问题：{e}")


def main():
    parser = argparse.ArgumentParser(description="Virtual Companion - 虚拟陪伴伙伴")
    parser.add_argument('--mode', choices=['interactive', 'server'], default='interactive',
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
