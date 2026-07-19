# S3バックアップ機能付きDawarich

このリポジトリは、セルフホスト型の位置履歴サーバーである[Dawarich](https://github.com/Freika/dawarich)のDocker Compose設定に、AWS IAMロール（短寿命の一時クレデンシャル）を使用したPostgreSQLデータベースの自動AWS S3バックアップ機能を追加したものです。

バックアップシステムは、シェルスクリプトを排除し、バックアップロジックとcronスケジューラに型定義されたPythonアプリケーションを使用するようにモダン化されています。

---

## アーキテクチャ

*   **dawarich_app**: 最新バージョンのDawarichを実行するメインのRailsアプリケーション。
*   **dawarich_db**: PostgreSQL 17データベース（ARM64/AMD64マルチアーキテクチャサポートのため `imresamu/postgis` を使用）。
*   **dawarich_sidekiq**: バックグラウンドジョブプロセッサ。
*   **dawarich_redis**: Sidekiqおよびキャッシュ用のRedis。
*   **dawarich_backup**: (カスタムPythonコンテナ) 型ヒント付きのPython cronスケジューラ (`entrypoint.py`) を実行する軽量コンテナ。定期的にPythonバックアップスクリプト (`backup.py`) を呼び出し、データベースをダンプしてAWS S3に安全にアップロードします。

```mermaid
graph TD
    subgraph ローカルサーバー
        dawarich_app[Dawarich Webアプリ] --> dawarich_db[(PostgreSQL 17 DB)]
        dawarich_app --> dawarich_redis[(Redis)]
        dawarich_sidekiq[Sidekiqワーカー] --> dawarich_db
        dawarich_sidekiq --> dawarich_redis
        dawarich_backup[Pythonバックアップサービス] -- pg_dumpall --> dawarich_db
    end
    subgraph AWSクラウド
        dawarich_backup -- 1. IAMロールの引き受け (STS) --> AWS_STS[AWS STS]
        dawarich_backup -- 2. 安全なアップロード (一時クレデンシャル) --> AWS_S3[(AWS S3バケット)]
    end
```

---

## 設定とAWS IAMロールのセットアップ

バックアップサービスは**オプションA: コンテナ内部でのロール引き受け (Container-Internal Role Assumption)**を実装しています。これは、S3とのやり取りに静的な認証情報ではなく、有効期限の短い一時的なセッションセッショントークンを使用するため、非常に安全です。

### 1. 必要なAWS設定
1.  **IAMロール (`DawarichBackupRole`)**:
    *   対象のS3バケットへの書き込み権限（例: `s3:PutObject`）を持つIAMロールを作成します。
    *   特定のIAMユーザーがこのロールを引き受けられるようにする信頼関係ポリシーを追加します：
        ```json
        {
          "Version": "2012-10-17",
          "Statement": [
            {
              "Effect": "Allow",
              "Principal": {
                "AWS": "arn:aws:iam::123456789012:user/DawarichBackupUser"
              },
              "Action": "sts:AssumeRole"
            }
          ]
        }
        ```
2.  **IAMユーザー (`DawarichBackupUser`)**:
    *   上記のロールを引き受ける権限（`sts:AssumeRole`）**のみ**を持つIAMユーザーを作成します。
    *   このユーザーのアクセスキーを生成し、`.env` ファイルに設定します。

---

## セットアップと実行

1.  **環境変数の設定:**
    `.env` のテンプレートをコピーするか、プロジェクトルートの `.env` を編集します。
    ```bash
    nano .env
    ```

    以下のAWS設定が行われていることを確認してください。
    ```ini
    # AssumeRole権限を持つAWSユーザーの認証情報
    AWS_ACCESS_KEY_ID=your_aws_user_access_key
    AWS_SECRET_ACCESS_KEY=your_aws_user_secret_key
    AWS_REGION=ap-northeast-1

    # 対象のロールとS3バケット
    AWS_ROLE_ARN=arn:aws:iam::123456789012:role/DawarichBackupRole
    S3_BUCKET_NAME=your-dawarich-backup-bucket
    BACKUP_SCHEDULE=0 3 * * * # Cronスケジュール (デフォルト: 毎日午前3時)
    ```

2.  **サービスの起動:**
    ```bash
    docker compose up -d --build
    ```
    *注意: バックアップコンテナ内にPython環境をビルドするために `--build` フラグが必要です。*

---

## バックアップと復元

### 自動バックアップ
バックアップは、`.env` で設定された `BACKUP_SCHEDULE` (cron式) に従って自動的に実行されます。
スケジューラ (`entrypoint.py`) は `croniter` を使用して次回の実行時間を計算し、バックアップを実行します。ファイルは次のパターンでS3にアップロードされます: `dawarich_db_dump_YYYYMMDD_HHMMSS.sql.gz`

### 手動バックアップ
すぐに手動でバックアップを実行するには：
```bash
docker exec dawarich_backup python3 /usr/local/bin/backup.py
```

### 復元 (Restore)
バックアップから復元するには：

1.  S3からホストマシンへ**バックアップファイルをダウンロード**します。
2.  データベースコンテナに**ファイルをコピー**します。
    ```bash
    docker cp backup.sql.gz dawarich_db:/tmp/backup.sql.gz
    ```
3.  **復元コマンドを実行します:**
    *警告: これにより既存のデータベースが上書きされます。*
    ```bash
    docker exec -it dawarich_db bash -c "gunzip -c /tmp/backup.sql.gz | psql -U postgres dawarich_development"
    ```