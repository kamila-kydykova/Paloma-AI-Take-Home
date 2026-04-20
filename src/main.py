import argparse
from pathlib import Path

from ai_client import AIClient
from config import load_settings
from crm_client import CRMClient
from logging_config import logger
from pipeline import CampaignPipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI-powered marketing content pipeline")
    parser.add_argument("--topic", required=True, help="Blog topic input")
    parser.add_argument(
        "--contacts",
        default="data/mock_contacts.json",
        help="Path to contacts JSON file",
    )
    parser.add_argument(
        "--live-crm",
        action="store_true",
        help="Use live HubSpot APIs when token is configured",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = Path(__file__).resolve().parent.parent
    settings = load_settings()

    crm_dry_run = not args.live_crm if args.live_crm else settings.default_dry_run
    logger.info(
        "Starting NovaMind Pipeline | "
        f"Topic: {args.topic} | "
        f"Default dry-run: {settings.default_dry_run} | "
        f"--live-crm: {args.live_crm} | "
        f"Effective CRM mode: {'dry_run' if crm_dry_run else 'live'}"
    )

    ai_client = AIClient(api_key=settings.openai_api_key, model=settings.openai_model)
    crm_client = CRMClient(
        access_token=settings.hubspot_access_token,
        base_url=settings.hubspot_base_url,
        dry_run=crm_dry_run,
    )

    pipeline = CampaignPipeline(project_root=root, ai_client=ai_client, crm_client=crm_client)
    
    try:
        report = pipeline.run(topic=args.topic, contacts_path=root / args.contacts)
        logger.info("Run complete successfully")
        print("\n" + "="*70)
        print(f"Topic: {report['topic']}")
        print(f"Content artifact: {report['content_file']}")
        print(f"CRM mode: {report['crm_mode']}")
        print(f"Campaigns created: {len(report['campaigns'])}")
        print("Performance Summary:")
        print(report["ai_summary"])
        print("="*70)
    except Exception as exc:
        logger.error(f"Pipeline failed: {exc}", exc_info=True)
        raise


if __name__ == "__main__":
    main()
