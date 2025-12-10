"""Classes for unpacking supported Google Ads ad types.

Note: The Google Ads API Python client library represents various campaign/ad
group/ad fields using protocol buffers. When accessing an unset field, a
protocol buffer message returns the default value for that field which is an
empty string for string types, see:

https://developers.google.com/protocol-buffers/docs/proto3#default

It's OK to unpack as the empty default value for unset boolean and repeated
fields (false and []). But you should not unpack as empty strings (i.e. ''), so
always check if an optional string field is set when unpacking various entities.

INCORRECT: the following code would unpack an empty string for all responsive
display ads where the call-to-action field (optional for this ad type) is not
set:

    cta = row.ad_group_ad.ad.responsive_display_ad.call_to_action_text
    self.add_component(
        Text(UsedAs.CTA, cta, cid)
    )

CORRECT: only unpack a CTA if it's set for the given ad:

    if cta := row.ad_group_ad.ad.responsive_display_ad.call_to_action_text:
        self.add_component(
            Text(UsedAs.CTA, cta, cid)
        )

You can use `getattr(entity, attribute_name, None)` to test if an object-level
optional attribute is present for the entity when writing check logic.

"""

import abc
import json
import enum
import base64
from datetime import datetime
from utils.google_ads_utils import loaders

class Campaign:
    """Represents a Google Ads campaign."""

    def __init__(self, row):
        customer = row.customer
        campaign = row.campaign

        self.account_id = str(customer.id)
        self.account_name = customer.descriptive_name
        self.campaign_id = campaign.id
        self.campaign_name = campaign.name
        self.status_campaign = campaign.status.name
        self.payment_mode = campaign.payment_mode.name
        self.end_date = datetime.strptime(campaign.end_date, "%Y-%m-%d").date()


class AdGroup:
    """Represents a Google Ads ad group."""

    def __init__(self, row):
        customer = row.customer
        campaign = row.campaign
        ad_group = row.ad_group

        self.account_id = str(customer.id)
        self.account_name = customer.descriptive_name
        self.campaign_id = campaign.id
        self.campaign_name = campaign.name
        self.status_campaign = campaign.status.name
        self.ad_group_id = ad_group.id
        self.ad_group_name = ad_group.name
        self.status_ad_group = ad_group.status.name


@enum.unique
class ComponentType(str, enum.Enum):
    TEXT = "TEXT"
    IMAGE = "IMAGE"
    YT_VIDEO = "YT_VIDEO"
    HTML5 = "HTML_5"


@enum.unique
class UsedAs(str, enum.Enum):
    """Use the most specific enum member for your component, and/or the one
    which is the most consistent with the API field naming."""

    # Text
    HEADLINE = "HEADLINE"
    DESCRIPTION = "DESCRIPTION"
    CTA = "CTA"
    LONG_HEADLINE = "LONG_HEADLINE"
    HEADLINE_1 = "HEADLINE_1"
    HEADLINE_2 = "HEADLINE_2"
    HEADLINE_3 = "HEADLINE_3"
    DESCRIPTION_1 = "DESCRIPTION_1"
    DESCRIPTION_2 = "DESCRIPTION_2"
    PATH_1 = "PATH_1"
    PATH_2 = "PATH_2"
    BREADCRUMB_1 = "BREADCRUMB_1"
    BREADCRUMB_2 = "BREADCRUMB_2"
    BUSINESS_NAME = "BUSINESS_NAME"
    PRICE_PREFIX = "PRICE_PREFIX"
    PROMO_TEXT = "PROMO_TEXT"
    # Image
    COMPANION_BANNER = "COMPANION_BANNER"
    MARKETING_IMAGE = "MARKETING_IMAGE"
    SQUARE_MARKETING_IMAGE = "SQUARE_MARKETING_IMAGE"
    LOGO_IMAGE = "LOGO_IMAGE"
    SQUARE_LOGO_IMAGE = "SQUARE_LOGO_IMAGE"
    PORTRAIT_MARKETING_IMAGE = "PORTRAIT_MARKETING_IMAGE"
    IMAGE = "IMAGE"
    # YT Video
    VIDEO = "VIDEO"
    # HTML5
    HTML5 = "HTML5"


class Component(abc.ABC):
    """Represents a component (e.g. text) used to create a Google Ads ad. Child
    classes should generate component ids according to the logic outlined in the
    'Asset processing deduplication' part of README.md."""
    
    @abc.abstractmethod
    def __init__(self, type, used_as, data):
        self.type = type
        self.used_as = used_as
        self.data = data

    # Components with the same id are considered equal even if their other
    # properties (used_as, pinned_position etc.) are different as they represent
    # the same underlying asset - this behaviour is later used to deduplicate
    # components
    def __eq__(self, other):
        if isinstance(other, Component):
            return self.id == other.id
        return False

    def __hash__(self):
        return hash(self.id)

    def __repr__(self):
        return f"({self.used_as}, {self.data})"


class Text(Component):
    """Text component used to create Google Ads ads."""

    def __init__(self, used_as, text, customer_id, *, performance_label=None, pinned_position=None, carousel_card=None):
        super().__init__(ComponentType.TEXT, used_as, text)
        self.asset_params = {
            "performance_label": performance_label,
            "pinned_position": pinned_position
        }
        self.carousel_card = carousel_card

        text_b64 = base64.b64encode(text.encode()).decode()
        text_cleaned = text_b64.replace("/", "?")
        self.id = f"ga-text/{customer_id}/{text_cleaned}"


class Image(Component):
    """Image component used to create Google Ads ads."""

    def __init__(self, used_as, image_url, customer_id, *, asset_id, carousel_card=None):
        super().__init__(ComponentType.IMAGE, used_as, image_url)
        self.carousel_card = carousel_card
        self.id = f"ga-image/{customer_id}/{asset_id}"


class YouTubeVideo(Component):
    """YouTube video component used to create Google Ads ads."""

    def __init__(self, used_as, video_id, customer_id, *, carousel_card=None):
        super().__init__(ComponentType.YT_VIDEO, used_as, video_id)
        self.carousel_card = carousel_card
        self.id = f"ga-video/{customer_id}/{video_id}"


class HTML5(Component):
    """HTML5 component used to create Google Ads ads."""

    # Note: It's not possible to download the ZIP files for MEDIA_BUNDLE assets
    # via the Google Ads API as of v11 (2022 July 28) therefore we're setting
    # the component's data field to "N/A"
    def __init__(self, used_as, customer_id, *, asset_id):
        super().__init__(ComponentType.HTML5, used_as, "N/A")
        self.id = f"ga-html5/{customer_id}/{asset_id}"


class Ad(abc.ABC):
    """Represents a Google Ads ad."""

    @abc.abstractmethod
    def __init__(self, row, ad_type):
        customer = row.customer
        campaign = row.campaign
        ad_group = row.ad_group
        ad_group_ad = row.ad_group_ad
        metrics = row.metrics

        self.account_id = str(customer.id)
        self.account_name = customer.descriptive_name
        self.campaign_id = campaign.id
        self.campaign_name = campaign.name
        self.ad_group_id = ad_group.id
        self.ad_group_name = ad_group.name
        self.ad_id = ad_group_ad.ad.id

        # If possible, ad_type should be the same as used in the Google Ads UI
        # (e.g. 'Discovery ad') instead of the API enum names (e.g. 
        # 'DISCOVERY_MULTI_ASSET_AD') to avoid ambiguity
        self.ad_type = ad_type

        if name := ad_group_ad.ad.name:
            self.name = name

        # Some ad types (e.g. app install/engagement ads) don't have a final URL
        if final_urls := ad_group_ad.ad.final_urls:
            self.final_url = final_urls[0]

        if final_mobile_urls := ad_group_ad.ad.final_mobile_urls:
            self.final_mobile_url = final_mobile_urls[0]

        if tracking_template := ad_group_ad.ad.tracking_url_template:
            self.tracking_template = tracking_template

        policy_summary = ad_group_ad.policy_summary
        self.policy_details = [
            entry.topic for entry in policy_summary.policy_topic_entries
        ]
        self.review_status = policy_summary.review_status.name
        self.approval_status = policy_summary.approval_status.name
        self.ad_strength = ad_group_ad.ad_strength.name
        self.action_items = [
            action_item for action_item in ad_group_ad.action_items
        ]

        self.labels = []
        for label in ad_group_ad.labels:
            label_id = label.split("/")[-1]
            label_name = loaders.load_labels(self.account_id)[label_id]
            self.labels.append(label_name)

        self.status_campaign = campaign.status.name
        self.status_ad_group = ad_group.status.name
        self.status_ad = ad_group_ad.status.name

        self.cost = metrics.cost_micros / 1e6
        self.impressions = metrics.impressions
        self.conversions = metrics.conversions
        self.clicks = metrics.clicks

        self.components = []

    def add_component(self, component) -> None:
        """Add a single component."""
        self.components.append(component)

    def add_components(self, components: list) -> None:
        """Add a list of components."""
        self.components.extend(components)

    def __repr__(self):
        return str(self.__dict__)

    def toJSONCompatible(self):
        """Custom JSON encoding for Ad and Component types."""
        def default(o):
            if isinstance(o, (Ad, Component)):
                return o.__dict__
            else:
                return json.JSONEncoder.default(self, o)

        return json.loads(json.dumps(self, default=default))


class TextAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Text ad")
        ad = row.ad_group_ad.ad.text_ad
        cid = self.account_id

        self.add_components([
            Text(UsedAs.HEADLINE, ad.headline, cid),
            Text(UsedAs.DESCRIPTION_1, ad.description1, cid),
            Text(UsedAs.DESCRIPTION_2, ad.description2, cid)
        ])


class ExpandedTextAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Expanded text ad")
        ad = row.ad_group_ad.ad.expanded_text_ad
        cid = self.account_id

        self.add_components([
            Text(UsedAs.HEADLINE_1, ad.headline_part1, cid),
            Text(UsedAs.HEADLINE_2, ad.headline_part2, cid),
            Text(UsedAs.DESCRIPTION_1, ad.description, cid)
        ])

        if headline_3 := ad.headline_part3:
            self.add_component(
                Text(UsedAs.HEADLINE_3, headline_3, cid)
            )

        if description_2 := ad.description2:
            self.add_component(
                Text(UsedAs.DESCRIPTION_2, description_2, cid)
            )

        if path1 := ad.path1:
            self.add_component(
                Text(UsedAs.PATH_1, path1, cid)
            )

        if path2 := ad.path2:
            self.add_component(
                Text(UsedAs.PATH_2, path2, cid)
            )


class CallAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Call ad")
        ad = row.ad_group_ad.ad.call_ad
        cid = self.account_id

        self.add_components([
            Text(UsedAs.BUSINESS_NAME, ad.business_name, cid),
            Text(UsedAs.DESCRIPTION_1, ad.description1, cid)
        ])

        if headline1 := ad.headline1:
            self.add_component(
                Text(UsedAs.HEADLINE_1, headline1, cid)
            )

        if headline2 := ad.headline2:
            self.add_component(
                Text(UsedAs.HEADLINE_2, headline2, cid)
            )

        if description2 := ad.description2:
            self.add_component(
                Text(UsedAs.DESCRIPTION_2, description2, cid)
            )

        if path1 := ad.path1:
            self.add_component(
                Text(UsedAs.PATH_1, path1, cid)
            )

        if path2 := ad.path2:
            self.add_component(
                Text(UsedAs.PATH_2, path2, cid)
            )


class ResponsiveSearchAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Responsive search ad")
        ad = row.ad_group_ad.ad.responsive_search_ad
        cid = self.account_id
            
        for headline in ad.headlines:
            position = headline.pinned_field.name
            performance = headline.asset_performance_label.name
            self.add_component(
                Text(
                    UsedAs.HEADLINE,
                    headline.text,
                    cid,
                    pinned_position=position,
                    performance_label=performance
                )
            )

        for description in ad.descriptions:
            position = headline.pinned_field.name
            performance = headline.asset_performance_label.name
            self.add_component(
                Text(
                    UsedAs.DESCRIPTION,
                    description.text,
                    cid,
                    pinned_position=position,
                    performance_label=performance
                )
            )

        if path1 := ad.path1:
            self.add_component(
                Text(UsedAs.PATH_1, path1, cid)
            )

        if path2 := ad.path2:
            self.add_component(
                Text(UsedAs.PATH_2, path2, cid)
            )


class ImageAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Image ad")
        ad = row.ad_group_ad.ad.image_ad
        cid = self.account_id

        asset_id = f"{self.ad_group_id}-{self.ad_id}"
        self.add_component(
            Image(UsedAs.IMAGE, ad.image_url, cid, asset_id=asset_id)
        )


class HTML5Ad(Ad):
    def __init__(self, row):
        super().__init__(row, "HTML5 ad")
        ad = row.ad_group_ad.ad.display_upload_ad
        cid = self.account_id

        asset_id = ad.media_bundle.asset.split("/")[-1]
        self.add_component(
            HTML5(UsedAs.HTML5, cid, asset_id=asset_id)
        )


class ResponsiveDisplayAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Responsive display ad")
        image_assets = loaders.load_image_assets(self.account_id)
        video_assets = loaders.load_youtube_video_assets(self.account_id)
        ad = row.ad_group_ad.ad.responsive_display_ad
        cid = self.account_id

        self.responsive_display_ad = {
            "allow_flexible_color": ad.allow_flexible_color,
            "format_setting": ad.format_setting.name,
            "enable_asset_enhancements": ad.control_spec.enable_asset_enhancements,
            "enable_autogen_video": ad.control_spec.enable_autogen_video
        }

        if main_color := ad.main_color:
            self.responsive_display_ad["main_color"] = main_color

        if accent_color := ad.accent_color:
            self.responsive_display_ad["accent_color"] = accent_color
            
        for headline in ad.headlines:
            self.add_component(
                Text(UsedAs.HEADLINE, headline.text, cid)
            )

        for description in ad.descriptions:
            self.add_component(
                Text(UsedAs.DESCRIPTION, description.text, cid)
            )

        self.add_components([
            Text(UsedAs.LONG_HEADLINE, ad.long_headline.text, cid),
            Text(UsedAs.BUSINESS_NAME, ad.business_name, cid)
        ])

        if cta := ad.call_to_action_text:
            self.add_component(
                Text(UsedAs.CTA, cta, cid)
            )

        for image in ad.marketing_images:
            asset_id = image.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.MARKETING_IMAGE,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )

        for image in ad.square_marketing_images:
            asset_id = image.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.SQUARE_MARKETING_IMAGE,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )

        for image in ad.logo_images:
            asset_id = image.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.LOGO_IMAGE,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )

        for image in ad.square_logo_images:
            asset_id = image.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.SQUARE_LOGO_IMAGE,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )
        
        for video in ad.youtube_videos:
            asset_id = video.asset.split("/")[-1]
            video_id = video_assets[asset_id]
            self.add_component(
                YouTubeVideo(UsedAs.VIDEO, video_id, cid)
            )

        if price_prefix := ad.price_prefix:
            self.add_component(
                Text(UsedAs.PRICE_PREFIX, price_prefix, cid)
            )

        if promo_text := ad.promo_text:
            self.add_component(
                Text(UsedAs.PROMO_TEXT, promo_text, cid)
            )


class DiscoveryAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Discovery ad")
        image_assets = loaders.load_image_assets(self.account_id)
        ad = row.ad_group_ad.ad.discovery_multi_asset_ad
        cid = self.account_id

        self.discovery_ad = {
            "lead_form_only": ad.lead_form_only
        }

        for headline in ad.headlines:
            self.add_component(
                Text(UsedAs.HEADLINE, headline.text, cid)
            )

        for description in ad.descriptions:
            self.add_component(
                Text(UsedAs.DESCRIPTION, description.text, cid)
            )

        self.add_component(
            Text(UsedAs.BUSINESS_NAME, ad.business_name, cid)
        )

        if cta := ad.call_to_action_text:
            self.add_component(
                Text(UsedAs.CTA, cta, cid)
            )

        for image in ad.marketing_images:
            asset_id = image.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.MARKETING_IMAGE,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )

        for image in ad.square_marketing_images:
            asset_id = image.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.SQUARE_MARKETING_IMAGE,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )

        for image in ad.portrait_marketing_images:
            asset_id = image.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.PORTRAIT_MARKETING_IMAGE,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )

        for image in ad.logo_images:
            asset_id = image.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.LOGO_IMAGE,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )


class DiscoveryCarouselAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Discovery carousel ad")
        image_assets = loaders.load_image_assets(self.account_id)
        carousel_card_assets = loaders.load_discovery_carousel_card_assets(
            self.account_id
        )
        ad = row.ad_group_ad.ad.discovery_carousel_ad
        cid = self.account_id

        # Note: According to the v11 API documentation (as of 2022 August 26),
        # discovery carousel ads have an ad-level 'call_to_action_text' field:
        # https://developers.google.com/google-ads/api/reference/rpc/v11/DiscoveryCarouselAdInfo
        # However, we're unable to set this field on the ad level using either
        # the UI or the Google Ads Editor (it only seems to be possible to set
        # a CTA on a card-level) so the ad-level CTA was skipped for processing
        # (but the card-level CTAs are still processed)

        self.add_components([
            Text(UsedAs.HEADLINE, ad.headline.text, cid),
            Text(UsedAs.DESCRIPTION, ad.description.text, cid),
            Text(UsedAs.BUSINESS_NAME, ad.business_name, cid)
        ])

        asset_id = ad.logo_image.asset.split("/")[-1]
        self.add_component(
            Image(
                UsedAs.LOGO_IMAGE,
                image_assets[asset_id],
                cid,
                asset_id=asset_id
            )
        )

        for counter, card in enumerate(ad.carousel_cards, start=1):
            card_asset_id = card.asset.split("/")[-1]
            card = carousel_card_assets[card_asset_id]
            card_number = f"CARD_{counter}"

            self.add_component(
                Text(
                    UsedAs.HEADLINE,
                    card.headline,
                    cid,
                    carousel_card=card_number
                )
            )

            if image := card.marketing_image_asset:
                asset_id = image.split("/")[-1]
                self.add_component(
                    Image(
                        UsedAs.MARKETING_IMAGE,
                        image_assets[asset_id],
                        cid,
                        asset_id=asset_id,
                        carousel_card=card_number
                    )
                )

            if image := card.square_marketing_image_asset:
                asset_id = image.split("/")[-1]
                self.add_component(
                    Image(
                        UsedAs.SQUARE_MARKETING_IMAGE,
                        image_assets[asset_id],
                        cid,
                        asset_id=asset_id,
                        carousel_card=card_number
                    )
                )

            if image := card.portrait_marketing_image_asset:
                asset_id = image.split("/")[-1]
                self.add_component(
                    Image(
                        UsedAs.PORTRAIT_MARKETING_IMAGE,
                        image_assets[asset_id],
                        cid,
                        asset_id=asset_id,
                        carousel_card=card_number
                    )
                )

            if cta := card.call_to_action_text:
                self.add_component(
                    Text(UsedAs.CTA, cta, cid, carousel_card=card_number)
                )


class ResponsiveVideoAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Responsive video ad")
        image_assets = loaders.load_image_assets(self.account_id)
        video_assets = loaders.load_youtube_video_assets(self.account_id)
        ad = row.ad_group_ad.ad.video_responsive_ad
        cid = self.account_id

        for headline in ad.headlines:
            self.add_component(
                Text(UsedAs.HEADLINE, headline.text, cid)
            )
        
        for long_headline in ad.long_headlines:
            self.add_component(
                Text(UsedAs.LONG_HEADLINE, long_headline.text, cid)
            )

        for description in ad.descriptions:
            self.add_component(
                Text(UsedAs.DESCRIPTION, description.text, cid)
            )

        for cta in ad.call_to_actions:
            self.add_component(
                Text(UsedAs.CTA, cta.text, cid)
            )

        for video in ad.videos:
            asset_id = video.asset.split("/")[-1]
            video_id = video_assets[asset_id]
            self.add_component(
                YouTubeVideo(UsedAs.VIDEO, video_id, cid)
            )

        for companion_banner in ad.companion_banners:
            asset_id = companion_banner.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.COMPANION_BANNER,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )

        if breadcrumb1 := ad.breadcrumb1:
            self.add_component(
                Text(UsedAs.BREADCRUMB_1, breadcrumb1, cid)
            )

        if breadcrumb2 := ad.breadcrumb2:
            self.add_component(
                Text(UsedAs.BREADCRUMB_2, breadcrumb2, cid)
            )


class BumperAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Bumper ad")
        image_assets = loaders.load_image_assets(self.account_id)
        video_assets = loaders.load_youtube_video_assets(self.account_id)
        ad = row.ad_group_ad.ad.video_ad
        cid = self.account_id

        # Note: bumper ads can optionally run with a CTA and also a headline
        # but it's not possible to access these two fields via the Google Ads
        # API as of v11 (2022 July 21)

        asset_id = ad.video.asset.split("/")[-1]
        video_id = video_assets[asset_id]
        self.add_component(
            YouTubeVideo(UsedAs.VIDEO, video_id, cid)
        )

        if companion_banner := ad.bumper.companion_banner:
            asset_id = companion_banner.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.COMPANION_BANNER,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )


class SkippableInStreamAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Skippable in-stream ad")
        image_assets = loaders.load_image_assets(self.account_id)
        video_assets = loaders.load_youtube_video_assets(self.account_id)
        ad = row.ad_group_ad.ad.video_ad
        cid = self.account_id

        asset_id = ad.video.asset.split("/")[-1]
        video_id = video_assets[asset_id]
        self.add_component(
            YouTubeVideo(UsedAs.VIDEO, video_id, cid)
        )

        if cta := ad.in_stream.action_button_label:
            self.add_component(
                Text(UsedAs.CTA, cta, cid)
            )

        if headline := ad.in_stream.action_headline:
            self.add_component(
                Text(UsedAs.HEADLINE, headline, cid)
            )

        if companion_banner := ad.in_stream.companion_banner:
            asset_id = companion_banner.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.COMPANION_BANNER,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )


class NonSkippableInStreamAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Non-skippable in-stream ad")
        image_assets = loaders.load_image_assets(self.account_id)
        video_assets = loaders.load_youtube_video_assets(self.account_id)
        ad = row.ad_group_ad.ad.video_ad
        cid = self.account_id

        asset_id = ad.video.asset.split("/")[-1]
        video_id = video_assets[asset_id]
        self.add_component(
            YouTubeVideo(UsedAs.VIDEO, video_id, cid)
        )

        if cta := ad.non_skippable.action_button_label:
            self.add_component(
                Text(UsedAs.CTA, cta, cid)
            )

        if headline := ad.non_skippable.action_headline:
            self.add_component(
                Text(UsedAs.HEADLINE, headline, cid)
            )

        if companion_banner := ad.non_skippable.companion_banner:
            asset_id = companion_banner.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.COMPANION_BANNER,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )


class InFeedVideoAd(Ad):
    def __init__(self, row):
        super().__init__(row, "In-feed video ad")
        video_assets = loaders.load_youtube_video_assets(self.account_id)
        ad = row.ad_group_ad.ad.video_ad
        cid = self.account_id

        # Note: in-feed video ads run with an auto-generated thumbnail image
        # but it's not possible to access this image via the Google Ads API as
        # of v11 (2022 July 21)

        asset_id = ad.video.asset.split("/")[-1]
        video_id = video_assets[asset_id]
        self.add_component(
            YouTubeVideo(UsedAs.VIDEO, video_id, cid)
        )

        self.add_components([
            Text(UsedAs.HEADLINE, ad.in_feed.headline, cid),
            Text(UsedAs.DESCRIPTION_1, ad.in_feed.description1, cid),
            Text(UsedAs.DESCRIPTION_2, ad.in_feed.description2, cid)
        ])


class AppInstallsAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Mobile app installs ad v2")
        image_assets = loaders.load_image_assets(self.account_id)
        video_assets = loaders.load_youtube_video_assets(self.account_id)
        ad = row.ad_group_ad.ad.app_ad
        cid = self.account_id

        # Note: According to the v11 API documentation (as of 2022 August 26),
        # app installs ads have a 'mandatory_ad_text' field, see:
        # https://developers.google.com/google-ads/api/reference/rpc/v11/AppAdInfo
        # Howevver, we're not sure what this field maps to in the Google Ads UI
        # so it was skipped for processing

        for headline in ad.headlines:
            self.add_component(
                Text(UsedAs.HEADLINE, headline.text, cid)
            )

        for description in ad.descriptions:
            self.add_component(
                Text(UsedAs.DESCRIPTION, description.text, cid)
            )

        for image in ad.images:
            asset_id = image.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.IMAGE,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )

        for video in ad.youtube_videos:
            asset_id = video.asset.split("/")[-1]
            video_id = video_assets[asset_id]
            self.add_component(
                YouTubeVideo(UsedAs.VIDEO, video_id, cid)
            )

        for html5 in ad.html5_media_bundles:
            asset_id = html5.asset.split("/")[-1]
            self.add_component(
                HTML5(UsedAs.HTML5, cid, asset_id=asset_id)
            )


class AppEngagementAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Mobile app engagement ad v2")
        image_assets = loaders.load_image_assets(self.account_id)
        video_assets = loaders.load_youtube_video_assets(self.account_id)
        ad = row.ad_group_ad.ad.app_engagement_ad
        cid = self.account_id

        for headline in ad.headlines:
            self.add_component(
                Text(UsedAs.HEADLINE, headline.text, cid)
            )

        for description in ad.descriptions:
            self.add_component(
                Text(UsedAs.DESCRIPTION, description.text, cid)
            )

        for image in ad.images:
            asset_id = image.asset.split("/")[-1]
            self.add_component(
                Image(
                    UsedAs.IMAGE,
                    image_assets[asset_id],
                    cid,
                    asset_id=asset_id
                )
            )

        for video in ad.videos:
            asset_id = video.asset.split("/")[-1]
            video_id = video_assets[asset_id]
            self.add_component(
                YouTubeVideo(UsedAs.VIDEO, video_id, cid)
            )


class ThirdPartyAd(Ad):
    def __init__(self, row):
        super().__init__(row, "Third party ad")


class UnsupportedAd(Ad):
    def __init__(self, row, ad_type_enum):
        ad_type = f"Unsupported ({ad_type_enum})"
        super().__init__(row, ad_type)

        # A catch-all transformer to ensure non-creative dependent ad level
        # checks (e.g. Overdue Ad) can also run for ad types that are currently
        # not fully supported by the Google Ads API

        # ad_type_enum should either be one of the AdType Google Ads API enums:
        # https://developers.google.com/google-ads/api/reference/rpc/v11/AdTypeEnum.AdType
