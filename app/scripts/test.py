import asyncio
from app.tasks.return_reminder import check_due_loans

async def main():
    await check_due_loans()

if __name__ == "__main__":
    asyncio.run(main())