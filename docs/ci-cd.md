# CI-CD Overview

## Structure


### CI


### CD

The deployment pretty much depends on your choice. As the configurations for different platforms differ hugely, it might be better to leave for yous to choose what you wish to use. You may wish to discuss with your customer and coach about this.

For reference, we have used Render (legacy code still in .gitlab-ci.yml) and later switched to Oracel Cloud Service. Most of the free platforms will have limits on volumes / storage, and Render cannot retain media files on redeployment, which eventually made us switch to OCS. The detailed deployment set-up will not be discussed here.

The feature of periodically payout artists must be running on a Linux virtual machine (with its current set-up).