"""Functions to load data from Google Ads using the Google Ads API, see:

https://developers.google.com/google-ads/api/docs/start

"""

import os
import logging
import pandas as pd
import utils.gcp_utils as gcp_utils
from functools import cache
from utils.google_ads_utils import queries
from utils.google_ads_utils import transformers
from google.ads.googleads.client import GoogleAdsClient

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

_VERSION = "v15" # Google Ads API version

def _get_client():
    """Retrieve Google Ads API credentials from GCP Secret Manager or local YAML
    file if the GOOGLE_ADS_CONFIGURATION_FILE_PATH env variable is set."""

    # For local testing/developent
    if config_path := os.environ.get("GOOGLE_ADS_CONFIGURATION_FILE_PATH"):
        logger.info(f"Using local Google Ads credentials from {config_path}")
        return GoogleAdsClient.load_from_storage(version=_VERSION)

    credentials = gcp_utils.get_secret(
        secret_name="mfg-media-tech-hub-googleads-api-creds",
        as_dict=False
    )
    return GoogleAdsClient.load_from_string(credentials, version=_VERSION)


def _run_query(customer_id, query):
    """Run a GAQL query."""
    client = _get_client()
    ga_service = client.get_service('GoogleAdsService', version=_VERSION)
    stream = ga_service.search_stream(customer_id=customer_id, query=query)
    # The streaming response iterator should remain in the same scope as the 
    # GoogleAdsService object while being used to avoid errors, hence returning
    # both objects as tuple, more info:
    # https://developers.google.com/google-ads/api/docs/client-libs/python/streaming-iterators
    return ga_service, stream


def load_child_accounts(manager_customer_id: str):
    """Fetch all enabled non-mamanger child accounts under a given Google Ads
    manager account.

    Returns:
        (list): List of lists, with an ["account_id","account_name"] 
            element for each child account.
    """
    query = queries.ChildAccountsGAQLBuilder().get_query()
    _, stream = _run_query(manager_customer_id, query)
    logger.info("Loading child accounts")

    accounts = []
    for batch in stream:
        for row in batch.results:
            accounts.append([
                row.customer_client.client_customer.split("/")[-1],
                row.customer_client.descriptive_name
            ])
    return accounts


@cache
def load_labels(customer_id):
    """Load all ENABLED labels under a customer into a
    {'label.id': 'label.name', ...} dict. Keys & values are strings."""
    query = queries.LabelGAQLBuilder().get_query()
    _, stream = _run_query(customer_id, query)
    logger.info("Loading labels")

    labels = {}
    for batch in stream:
        for row in batch.results:
            labels[str(row.label.id)] = row.label.name
    return labels


def load_text_assets(customer_id: str):
    """Load all TEXT assets under a customer into a
    {'asset.id': 'asset_value', ...} dict, where asset_value is the text value
    of the asset. Keys & values are strings."""
    query = queries.TextAssetGAQLBuilder().get_query()
    _, stream = _run_query(customer_id, query)
    logger.info("Loading text assets")
       
    text_assets = {}
    for batch in stream:
        for row in batch.results:
            asset_id = str(row.asset.id)
            text = row.asset.text_asset.text
            text_assets[asset_id] = text
    return text_assets


@cache
def load_image_assets(customer_id):
    """Load all IMAGE assets under a customer into a
    {'asset.id': 'asset_value', ...} dict, where asset_value is the URL that
    returns the image with its height and width. Keys & values are strings."""
    query = queries.ImageAssetGAQLBuilder().get_query()
    _, stream = _run_query(customer_id, query)
    logger.info("Loading image assets")

    image_assets = {}
    for batch in stream:
        for row in batch.results:
            asset_id = str(row.asset.id)
            image_url = row.asset.image_asset.full_size.url
            image_assets[asset_id] = image_url
    return image_assets


@cache
def load_youtube_video_assets(customer_id):
    """Load all YOUTUBE_VIDEO assets under a customer into a
    {'asset.id': 'asset_value', ...} dict, where asset_value is the 11 character
    YouTube video id (e.g. ''). Keys & values are strings."""
    query = queries.YouTubeVideoAssetGAQLBuilder().get_query()
    _, stream = _run_query(customer_id, query)
    logger.info("Loading YouTube video assets")

    video_assets = {}
    for batch in stream:
        for row in batch.results:
            asset_id = str(row.asset.id)
            yt_video_id = row.asset.youtube_video_asset.youtube_video_id
            video_assets[asset_id] = yt_video_id
    return video_assets


@cache
def load_discovery_carousel_card_assets(customer_id):
    """Load all DISCOVERY_CAROUSEL_CARD assets under a customer into a
    {'asset.id': 'asset_value', ...} dict, where asset_value is an instance of
    DiscoveryCarouselCardAsset as described on:

    https://developers.google.com/google-ads/api/reference/rpc/v11/DiscoveryCarouselCardAsset
    
    """
    query = queries.DiscoveryCarouselCardAssetGAQLBuilder().get_query()
    _, stream = _run_query(customer_id, query)
    logger.info("Loading discovery carousel card assets")

    carousel_card_assets = {}
    for batch in stream:
        for row in batch.results:
            asset_id = str(row.asset.id)
            asset = row.asset.discovery_carousel_card_asset
            carousel_card_assets[asset_id] = asset
    return carousel_card_assets


def load_rsa_asset_combinations(customer_id: str, **kwargs):
    """Load asset combinations served across responsive search ads for a given
    Google Ads account and date range, see:
    
    https://developers.google.com/google-ads/api/reference/rpc/v11/AdGroupAdAssetCombinationView

    Returns: pd.DataFrame with an asset combination per row. Rows are
        sorted by `impressions` column in descending order where `impressions`
        is the total number of impressions a given asset combination has served
        for a specific ad for the selected time period.

    """
    if kwargs.get("label_id") is not None:
        kwargs["customer_id"] = customer_id  
    query = queries.RSAAdAssetCombinationGAQLBuilder(**kwargs).get_query()
    _, stream = _run_query(customer_id, query)
    logger.info("Loading RSA asset combinations")
    text_assets = load_text_assets(customer_id)

    data = []
    for batch in stream:
        for row in batch.results:
            asset_combination = {}
            asset_combination["campaign_id"] = row.campaign.id
            asset_combination["campaign_name"] = row.campaign.name
            asset_combination["ad_group_id"] = row.ad_group.id
            asset_combination["ad_group_name"] = row.ad_group.name
            asset_combination["ad_id"] = row.ad_group_ad.ad.id
            asset_combination["impressions"] = row.metrics.impressions

            served_assets = row.ad_group_ad_asset_combination_view.served_assets
            for asset in served_assets:
                field_type = asset.served_asset_field_type.name.lower()
                asset_id = asset.asset.split("/")[-1]
                text = text_assets[asset_id]
                asset_combination[field_type] = text
            data.append(asset_combination)
    df = pd.DataFrame(data)
    return df


def load_campaigns(customer_id):
    query = queries.CampaignGAQLBuilder().get_query()
    _, stream = _run_query(customer_id, query)
    logger.info("Loading campaigns")

    data = []
    for batch in stream:
        for row in batch.results:
            campaign = transformers.Campaign(row)
            data.append(campaign)
    return data


def load_ad_groups(customer_id):
    query = queries.AdGroupGAQLBuilder().get_query()
    _, stream = _run_query(customer_id, query)
    logger.info("Loading ad groups")

    data = []
    for batch in stream:
        for row in batch.results:
            ad_group = transformers.AdGroup(row)
            data.append(ad_group)
    return data


def load_ads(customer_id):
    query = queries.AdGAQLBuilder().get_query()
    _, stream = _run_query(customer_id, query)
    logger.info("Loading ads")

    # Loader functions should be cached within runs but not between runs, so
    # label/image asset/etc. queries will only be pulled from the API once per
    # run (vs. re-pullign them for every single ad when unpacking in
    # transformers.py). But checks should always run on the freshest Google Ads
    # data (hence clearing caches for each new run) so they pick up newly
    # launched labels/images/etc.
    load_labels.cache_clear()
    load_image_assets.cache_clear()
    load_youtube_video_assets.cache_clear()
    load_discovery_carousel_card_assets.cache_clear()

    data = []
    for batch in stream:
        for row in batch.results:
            ad_type = row.ad_group_ad.ad.type_.name
            if ad_type == "TEXT_AD":
                ad = transformers.TextAd(row)
            elif ad_type == "EXPANDED_TEXT_AD":
                ad = transformers.ExpandedTextAd(row)
            elif ad_type == "CALL_AD":
                ad = transformers.CallAd(row)
            elif ad_type == "RESPONSIVE_SEARCH_AD":
                ad = transformers.ResponsiveSearchAd(row)
            elif ad_type == "IMAGE_AD":
                ad = transformers.ImageAd(row)
            elif ad_type == "HTML5_UPLOAD_AD":
                ad = transformers.HTML5Ad(row)
            elif ad_type == "LEGACY_RESPONSIVE_DISPLAY_AD":
                ad = transformers.ResponsiveAd(row)
            elif ad_type == "RESPONSIVE_DISPLAY_AD":
                ad = transformers.ResponsiveDisplayAd(row)
            elif ad_type == "DISCOVERY_MULTI_ASSET_AD":
                ad = transformers.DiscoveryAd(row)
            elif ad_type == "DISCOVERY_CAROUSEL_AD":
                ad = transformers.DiscoveryCarouselAd(row)
            elif ad_type == "VIDEO_RESPONSIVE_AD":
                ad = transformers.ResponsiveVideoAd(row)
            elif ad_type == "VIDEO_BUMPER_AD":
                ad = transformers.BumperAd(row)
            elif ad_type == "VIDEO_TRUEVIEW_IN_STREAM_AD":
                ad = transformers.SkippableInStreamAd(row)
            elif ad_type == "VIDEO_NON_SKIPPABLE_IN_STREAM_AD":
                ad = transformers.NonSkippableInStreamAd(row)
            elif ad_type == "IN_FEED_VIDEO_AD":
                ad = transformers.InFeedVideoAd(row)
            elif ad_type == "APP_AD":
                ad = transformers.AppInstallsAd(row)
            elif ad_type == "APP_ENGAGEMENT_AD":
                ad = transformers.AppEngagementAd(row)
            elif ad_type == "UNKNOWN" and "_BAN_" in row.ad_group_ad.ad.name:
                # As of API v11, Third party ads (i.e. banners served from
                # Campaign Manager) are unsupported by the Google Ads API, but
                # they can still be recognised by having '_BAN_' in the ad's
                # name (i.e. Campaign Manager placement name) due to
                # Olive/Essence AdOps naming conventions
                ad = transformers.ThirdPartyAd(row)
            else:
                ad = transformers.UnsupportedAd(row, ad_type)
            data.append(ad)
    return data
