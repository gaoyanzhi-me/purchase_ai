"""
测试所有外部服务连接
"""
import logging
import sys

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def test_minio():
    """测试 MinIO 对象存储连接"""
    from minio import Minio
    from dotenv import load_dotenv
    import os
    load_dotenv()

    try:
        endpoint = os.getenv("MINIO_ENDPOINT")
        access_key = os.getenv("MINIO_ACCESS_KEY")
        secret_key = os.getenv("MINIO_SECRET_KEY")
        bucket_name = os.getenv("MINIO_BUCKET_NAME")
        logger.info(f"正在连接 MinIO: {endpoint}, bucket={bucket_name}")

        client = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=False)

        if client.bucket_exists(bucket_name):
            logger.info(f"✅ MinIO 连接成功！Bucket '{bucket_name}' 已存在")
        else:
            logger.warning(f"⚠️ MinIO 连接成功，但 Bucket '{bucket_name}' 不存在")
        return True
    except Exception as e:
        logger.error(f"❌ MinIO 连接失败: {e}")
        return False


def test_mysql():
    """测试 MySQL 连接"""
    from dotenv import load_dotenv
    import os
    load_dotenv()

    host = os.getenv("MYSQL_HOST")
    port = int(os.getenv("MYSQL_PORT", "3306"))
    user = os.getenv("MYSQL_USER")
    password = os.getenv("MYSQL_PASSWORD")
    database = os.getenv("MYSQL_DATABASE")

    try:
        import pymysql
        logger.info(f"正在连接 MySQL: {host}:{port}, db={database}")

        conn = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
            connect_timeout=5,
        )
        cursor = conn.cursor()
        cursor.execute("SELECT VERSION()")
        version = cursor.fetchone()
        logger.info(f"✅ MySQL 连接成功！Version: {version[0]}")
        cursor.close()
        conn.close()
        return True
    except ImportError:
        logger.info("⚠️ 跳过 MySQL 测试 (未安装 pymysql)")
        return None
    except Exception as e:
        logger.error(f"❌ MySQL 连接失败: {e}")
        return False


def test_redis():
    """测试 Redis 连接"""
    from dotenv import load_dotenv
    import os
    load_dotenv()

    host = os.getenv("REDIS_HOST")
    port = int(os.getenv("REDIS_PORT", "6379"))
    password = os.getenv("REDIS_PASSWORD")
    db = int(os.getenv("REDIS_DB", "0"))

    try:
        import redis
        logger.info(f"正在连接 Redis: {host}:{port}, db={db}")

        r = redis.Redis(
            host=host,
            port=port,
            password=password,
            db=db,
            socket_connect_timeout=5,
        )
        r.ping()
        logger.info("✅ Redis 连接成功！")
        return True
    except ImportError:
        logger.info("⚠️ 跳过 Redis 测试 (未安装 redis-py)")
        return None
    except Exception as e:
        logger.error(f"❌ Redis 连接失败: {e}")
        return False


def test_openai():
    """测试 OpenAI API (硅基流动)"""
    from dotenv import load_dotenv
    import os
    load_dotenv()

    try:
        from openai import OpenAI
        api_key = os.getenv("OPENAI_API_KEY")
        base_url = os.getenv("OPENAI_API_BASE")
        model = os.getenv("LLM_DEFAULT_MODEL")

        if api_key == "xxxx":
            logger.warning("⚠️ 跳过 OpenAI API 测试 (API key 未配置)")
            return None

        logger.info(f"正在测试 OpenAI API: {base_url}, model={model}")

        client = OpenAI(api_key=api_key, base_url=base_url)
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "1+1等于几？请只回答数字。"}],
            max_tokens=10,
        )
        answer = response.choices[0].message.content
        logger.info(f"✅ OpenAI API 连接成功！回答: {answer}")
        return True
    except ImportError:
        logger.info("⚠️ 跳过 OpenAI API 测试 (未安装 openai)")
        return None
    except Exception as e:
        logger.error(f"❌ OpenAI API 连接失败: {e}")
        return False


def main():
    logger.info("=" * 60)
    logger.info("开始测试所有外部服务连接...")
    logger.info("=" * 60)

    results = {}

    # 存储
    results["MinIO"] = test_minio()

    # 数据库
    results["MySQL"] = test_mysql()
    results["Redis"] = test_redis()

    # AI
    results["OpenAI API"] = test_openai()

    # 汇总
    print("\n" + "=" * 60)
    print("连接测试结果汇总：")
    print("=" * 60)
    for name, ok in results.items():
        if ok is None:
            print(f"  ⬜ {name}: 已跳过（依赖未安装或未配置）")
        elif ok:
            print(f"  ✅ {name}: 连接成功")
        else:
            print(f"  ❌ {name}: 连接失败")
    print("=" * 60)


if __name__ == "__main__":
    main()
