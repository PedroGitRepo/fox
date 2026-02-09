import asyncio
import aiomysql
import os
from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

async def update_database():
    conn = await aiomysql.connect(
        host=os.environ.get('MYSQL_HOST', 'localhost'),
        port=int(os.environ.get('MYSQL_PORT', 3306)),
        user=os.environ.get('MYSQL_USER', 'root'),
        password=os.environ.get('MYSQL_PASSWORD', ''),
        db=os.environ.get('MYSQL_DB', 'fox_db'),
        charset='utf8mb4'
    )
    
    try:
        async with conn.cursor() as cursor:
            # Criar tabela de endereços
            print("Criando tabela client_addresses...")
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS client_addresses (
                    id VARCHAR(36) PRIMARY KEY,
                    client_id VARCHAR(36) NOT NULL,
                    cep VARCHAR(10) NOT NULL,
                    street VARCHAR(255) NOT NULL,
                    number VARCHAR(50) NOT NULL,
                    complement VARCHAR(255),
                    neighborhood VARCHAR(255) NOT NULL,
                    city VARCHAR(255) NOT NULL,
                    state VARCHAR(2) NOT NULL,
                    is_default BOOLEAN NOT NULL DEFAULT FALSE,
                    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_client_id (client_id),
                    INDEX idx_cep (cep),
                    INDEX idx_is_default (is_default),
                    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            print("✓ Tabela client_addresses criada")
            
            # Criar tabela de telefones
            print("Criando tabela client_phones...")
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS client_phones (
                    id VARCHAR(36) PRIMARY KEY,
                    client_id VARCHAR(36) NOT NULL,
                    phone VARCHAR(50) NOT NULL,
                    phone_type ENUM('mobile', 'landline', 'commercial') NOT NULL DEFAULT 'mobile',
                    is_default BOOLEAN NOT NULL DEFAULT FALSE,
                    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_client_id (client_id),
                    INDEX idx_is_default (is_default),
                    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            print("✓ Tabela client_phones criada")
            
            # Verificar se coluna address_id já existe
            await cursor.execute("""
                SELECT COUNT(*) as count FROM information_schema.COLUMNS 
                WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'orders' AND COLUMN_NAME = 'address_id'
            """, (os.environ.get('MYSQL_DB', 'fox_db'),))
            result = await cursor.fetchone()
            
            if result[0] == 0:
                print("Adicionando coluna address_id na tabela orders...")
                await cursor.execute("""
                    ALTER TABLE orders 
                    ADD COLUMN address_id VARCHAR(36) AFTER delivery_address,
                    ADD INDEX idx_address_id (address_id)
                """)
                print("✓ Coluna address_id adicionada")
                
                # Tornar delivery_address opcional
                print("Modificando coluna delivery_address...")
                await cursor.execute("""
                    ALTER TABLE orders MODIFY delivery_address TEXT NULL
                """)
                print("✓ Coluna delivery_address modificada")
                
                # Adicionar foreign key
                print("Adicionando foreign key para address_id...")
                await cursor.execute("""
                    ALTER TABLE orders 
                    ADD CONSTRAINT fk_orders_address 
                    FOREIGN KEY (address_id) REFERENCES client_addresses(id) ON DELETE SET NULL
                """)
                print("✓ Foreign key adicionada")
            else:
                print("✓ Coluna address_id já existe")
            
            await conn.commit()
            print("\n✅ Banco de dados atualizado com sucesso!")
            
    except Exception as e:
        print(f"❌ Erro ao atualizar banco: {e}")
        await conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    asyncio.run(update_database())
