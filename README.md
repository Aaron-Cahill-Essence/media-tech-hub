# MFG Media Tech Hub Streamlit

A collection of Streamlit tools developed for various MFG teams globally, deployed using App Engine under the `essence-mt-mfg-clienttools` GCP project.

## Environments

- production: https://essence-mt-mfg-clienttools.nw.r.appspot.com/
- staging: https://staging-dot-essence-mt-mfg-clienttools.nw.r.appspot.com/

## Access control

Identity-Aware Proxy (IAP) is used for access control. Granting IAP permissions directly should be avoided, instead users can be granted access indirectly via the following mailers:

### gcp-mfg-media-tech-hub-users@mediafuturesgroup.com

Membership on this mailer alone will grant access to the *production version only*. Ideally, users will be added to this alias via regional activation/planning mailers, but granting direct membership should also be fine for users who cannot/should not be added to the regional ones. Membership for mailers/users can be granted under https://groups.google.com/a/mediafuturesgroup.com/g/gcp-mfg-media-tech-hub-users/members.

**Once users are in, they have access to all tools. Be careful with adding extra members as Media Tech Hub is using "hard coded" Google Ads credentials, meaning users could end up fetching data for platform accounts they themselves do not have direct access to.**

### gcp-media-activation-technology@essenceglobal.com

Membership on this mailer will grant access to *both the production and staging versions*. The staging version should be reserved for testing tools by MT team members only, with activation/planning users testing tools in the production version.