"""Classes for generating GAQL queries, see:

https://developers.google.com/google-ads/api/docs/query/overview

"""
from abc import ABCMeta, abstractmethod

class BaseGAQLBuilder(metaclass=ABCMeta):
    """Abstract base class for building GAQL queries.
    
    Required attributes for child classes to implement:
        - resource (string)
        - fields (list of strings)

    Optional attributes for child classes to implement:
        - conditions (list of strings)
        - order_by (list of strings)
        - limit (integer)

    """
    conditions = None # []
    order_by = None # []
    limit = None # ''

    @property
    @abstractmethod
    def resource(self):
        pass

    @property
    @abstractmethod
    def fields(self):
        pass

    def get_query(self) -> str:
        """Return a GAQL query."""

        fields = ', '.join(self.fields)
        conditions = f"WHERE {' AND '.join(self.conditions)}" if self.conditions is not None else ''
        order_by = f"ORDER BY {', '.join(self.order_by)}" if self.order_by is not None else ''
        limit = f"LIMIT {self.limit}" if self.limit is not None else ''

        query = f"SELECT {fields} FROM {self.resource} " \
                f"{conditions} {order_by} {limit} " \
                f"PARAMETERS omit_unselected_resource_names=true"
        return query


class ChildAccountsGAQLBuilder(BaseGAQLBuilder):
    resource = "customer_client"
    
    fields = [
        "customer_client.client_customer",
        "customer_client.descriptive_name"
    ]

    conditions = [
        "customer_client.status = ENABLED",
        "customer_client.manager = FALSE",
        "customer_client.level > 0"
    ]


class RSAAdAssetCombinationGAQLBuilder(BaseGAQLBuilder):
    resource = "ad_group_ad_asset_combination_view"
    
    fields = [
        "campaign.id",
        "campaign.name",
        "ad_group.id",
        "ad_group.name",
        "ad_group_ad.ad.id",
        "ad_group_ad_asset_combination_view.served_assets",
        "metrics.impressions"
    ]

    order_by = [
        "metrics.impressions DESC"
    ]

    def __init__(
        self,
        *,
        start_date,
        end_date,
        campaign_name_filter=None,
        ad_group_name_filter=None,
        label_id=None,
        customer_id=None
        ):
        self.conditions = [
            f"ad_group_ad.ad.type = 'RESPONSIVE_SEARCH_AD'",
            f"segments.date BETWEEN '{start_date}' AND '{end_date}'",
            "metrics.impressions > 0"
        ]
        if campaign_name_filter is not None:
            self.conditions.append(
                f"campaign.name LIKE '%{campaign_name_filter}%'"
            )
        if ad_group_name_filter is not None:
            self.conditions.append(
                f"ad_group.name LIKE '%{ad_group_name_filter}%'"
            )
        if label_id is not None:
            if customer_id is None:
                raise ValueError("customer_id must also be provided if label_id"
                    " is provided")
            label_resource_name = f"customers/{customer_id}/labels/{label_id}"
            self.conditions.append(
                f"ad_group_ad.labels CONTAINS ANY ('{label_resource_name}')"
            )


class LabelGAQLBuilder(BaseGAQLBuilder):
    resource = "label"
    fields=["label.id", "label.name"]
    conditions=["label.status = 'ENABLED'"]


class TextAssetGAQLBuilder(BaseGAQLBuilder):
    resource = "asset"
    fields = [
        "asset.id",
        "asset.text_asset.text"
    ]
    conditions=["asset.type = 'TEXT'"]


class ImageAssetGAQLBuilder(BaseGAQLBuilder):
    resource = "asset"
    fields = [
        "asset.id",
        "asset.image_asset.full_size.url"
    ]
    conditions=["asset.type = 'IMAGE'"]


class YouTubeVideoAssetGAQLBuilder(BaseGAQLBuilder):
    resource = "asset"
    fields = [
        "asset.id",
        "asset.youtube_video_asset.youtube_video_id"
    ]
    conditions=["asset.type = 'YOUTUBE_VIDEO'"]


class DiscoveryCarouselCardAssetGAQLBuilder(BaseGAQLBuilder):
    resource = "asset"
    fields = [
        "asset.id",
        "asset.discovery_carousel_card_asset.marketing_image_asset",
        "asset.discovery_carousel_card_asset.square_marketing_image_asset",
        "asset.discovery_carousel_card_asset.portrait_marketing_image_asset",
        "asset.discovery_carousel_card_asset.headline",
        "asset.discovery_carousel_card_asset.call_to_action_text"
    ]
    conditions = ["asset.type = 'DISCOVERY_CAROUSEL_CARD'"]


class CampaignGAQLBuilder(BaseGAQLBuilder):
    resource = "campaign"

    fields = [
        "customer.id",
        "customer.descriptive_name",
        "campaign.id",
        "campaign.name",
        "campaign.status",
        "campaign.payment_mode",
        "campaign.end_date"
    ]

    conditions = [
        "campaign.status = 'ENABLED'",
        "campaign.serving_status != 'ENDED'"
    ]


class AdGroupGAQLBuilder(BaseGAQLBuilder):
    resource = "ad_group"
    
    fields = [
        "customer.id",
        "customer.descriptive_name",
        "campaign.id",
        "campaign.name",
        "campaign.status",
        "ad_group.id",
        "ad_group.name",
        "ad_group.status"
    ]

    conditions = [
        "campaign.status = 'ENABLED'",
        "campaign.serving_status != 'ENDED'",
        "ad_group.status = 'ENABLED'"
    ]


class AdGAQLBuilder(BaseGAQLBuilder):
    resource = "ad_group_ad"
    
    fields = [
        "customer.id",
        "customer.descriptive_name",
        "campaign.id",
        "campaign.name",
        "campaign.status",
        "ad_group.id",
        "ad_group.name",
        "ad_group.status",
        "ad_group_ad.ad.id",
        "ad_group_ad.ad.type",
        "ad_group_ad.ad.name",
        "ad_group_ad.ad.final_urls",
        "ad_group_ad.ad.final_mobile_urls",
        "ad_group_ad.ad.tracking_url_template",
        "ad_group_ad.status",
        "ad_group_ad.policy_summary.policy_topic_entries",
        "ad_group_ad.policy_summary.review_status",
        "ad_group_ad.policy_summary.approval_status",
        "ad_group_ad.ad_strength",
        "ad_group_ad.action_items",
        "ad_group_ad.labels",
        "metrics.cost_micros",
        "metrics.impressions",
        "metrics.clicks",
        "metrics.conversions",
        # Text ad
        "ad_group_ad.ad.text_ad.headline",
        "ad_group_ad.ad.text_ad.description1",
        "ad_group_ad.ad.text_ad.description2",
        # Expanded text ad
        "ad_group_ad.ad.expanded_text_ad.headline_part1",
        "ad_group_ad.ad.expanded_text_ad.headline_part2",
        "ad_group_ad.ad.expanded_text_ad.headline_part3",
        "ad_group_ad.ad.expanded_text_ad.description",
        "ad_group_ad.ad.expanded_text_ad.description2",
        "ad_group_ad.ad.expanded_text_ad.path1",
        "ad_group_ad.ad.expanded_text_ad.path2",
        # Call ad
        "ad_group_ad.ad.call_ad.business_name",
        "ad_group_ad.ad.call_ad.headline1",
        "ad_group_ad.ad.call_ad.headline2",
        "ad_group_ad.ad.call_ad.description1",
        "ad_group_ad.ad.call_ad.description2",
        "ad_group_ad.ad.call_ad.path1",
        "ad_group_ad.ad.call_ad.path2",
        # Responsive search ad
        "ad_group_ad.ad.responsive_search_ad.headlines",
        "ad_group_ad.ad.responsive_search_ad.descriptions",
        "ad_group_ad.ad.responsive_search_ad.path1",
        "ad_group_ad.ad.responsive_search_ad.path2",
        # Image ad
        "ad_group_ad.ad.image_ad.image_url",
        # HTML5 ad
        "ad_group_ad.ad.display_upload_ad.media_bundle",
        # Responsive display ad
        "ad_group_ad.ad.responsive_display_ad.marketing_images",
        "ad_group_ad.ad.responsive_display_ad.square_marketing_images",
        "ad_group_ad.ad.responsive_display_ad.logo_images",
        "ad_group_ad.ad.responsive_display_ad.square_logo_images",
        "ad_group_ad.ad.responsive_display_ad.headlines",
        "ad_group_ad.ad.responsive_display_ad.long_headline",
        "ad_group_ad.ad.responsive_display_ad.descriptions",
        "ad_group_ad.ad.responsive_display_ad.youtube_videos",
        "ad_group_ad.ad.responsive_display_ad.format_setting",
        "ad_group_ad.ad.responsive_display_ad.control_spec.enable_asset_enhancements",
        "ad_group_ad.ad.responsive_display_ad.control_spec.enable_autogen_video",
        "ad_group_ad.ad.responsive_display_ad.business_name",
        "ad_group_ad.ad.responsive_display_ad.main_color",
        "ad_group_ad.ad.responsive_display_ad.accent_color",
        "ad_group_ad.ad.responsive_display_ad.allow_flexible_color",
        "ad_group_ad.ad.responsive_display_ad.call_to_action_text",
        "ad_group_ad.ad.responsive_display_ad.price_prefix",
        "ad_group_ad.ad.responsive_display_ad.promo_text",
        # Discovery ad
        "ad_group_ad.ad.discovery_multi_asset_ad.marketing_images",
        "ad_group_ad.ad.discovery_multi_asset_ad.square_marketing_images",
        "ad_group_ad.ad.discovery_multi_asset_ad.portrait_marketing_images",
        "ad_group_ad.ad.discovery_multi_asset_ad.logo_images",
        "ad_group_ad.ad.discovery_multi_asset_ad.headlines",
        "ad_group_ad.ad.discovery_multi_asset_ad.descriptions",
        "ad_group_ad.ad.discovery_multi_asset_ad.business_name",
        "ad_group_ad.ad.discovery_multi_asset_ad.call_to_action_text",
        "ad_group_ad.ad.discovery_multi_asset_ad.lead_form_only",
        # Discovery carousel ad
        "ad_group_ad.ad.discovery_carousel_ad.business_name",
        "ad_group_ad.ad.discovery_carousel_ad.logo_image",
        "ad_group_ad.ad.discovery_carousel_ad.headline",
        "ad_group_ad.ad.discovery_carousel_ad.description",
        "ad_group_ad.ad.discovery_carousel_ad.carousel_cards",
        # Responsive video ad
        "ad_group_ad.ad.video_responsive_ad.headlines",
        "ad_group_ad.ad.video_responsive_ad.long_headlines",
        "ad_group_ad.ad.video_responsive_ad.descriptions",
        "ad_group_ad.ad.video_responsive_ad.call_to_actions",
        "ad_group_ad.ad.video_responsive_ad.videos",
        "ad_group_ad.ad.video_responsive_ad.companion_banners",
        "ad_group_ad.ad.video_responsive_ad.breadcrumb1",
        "ad_group_ad.ad.video_responsive_ad.breadcrumb2",
        # All video ad types apart from Responsive video ad
        "ad_group_ad.ad.video_ad.video.asset",
        # Bumper ad
        "ad_group_ad.ad.video_ad.bumper.companion_banner.asset",
        # Skippable in-stream ad
        "ad_group_ad.ad.video_ad.in_stream.action_button_label",
        "ad_group_ad.ad.video_ad.in_stream.action_headline",
        "ad_group_ad.ad.video_ad.in_stream.companion_banner.asset",
        # Non-skippable in-stream ad
        "ad_group_ad.ad.video_ad.non_skippable.companion_banner.asset",
        "ad_group_ad.ad.video_ad.non_skippable.action_button_label",
        "ad_group_ad.ad.video_ad.non_skippable.action_headline",
        # In-feed video ad
        "ad_group_ad.ad.video_ad.in_feed.headline",
        "ad_group_ad.ad.video_ad.in_feed.description1",
        "ad_group_ad.ad.video_ad.in_feed.description2",
        # Mobile app installs ad v2
        "ad_group_ad.ad.app_ad.headlines",
        "ad_group_ad.ad.app_ad.descriptions",
        "ad_group_ad.ad.app_ad.images",
        "ad_group_ad.ad.app_ad.youtube_videos",
        "ad_group_ad.ad.app_ad.html5_media_bundles",
        # Mobile app engagement ad v2
        "ad_group_ad.ad.app_engagement_ad.headlines",
        "ad_group_ad.ad.app_engagement_ad.descriptions",
        "ad_group_ad.ad.app_engagement_ad.images",
        "ad_group_ad.ad.app_engagement_ad.videos"
    ]

    conditions = [
        "campaign.status = 'ENABLED'",
        "ad_group.status = 'ENABLED'",
        "ad_group_ad.status = 'ENABLED'",
        "campaign.serving_status != 'ENDED'"
    ]
