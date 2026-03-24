# Handover to next year

This page contains future development suggestions.

## project status

During the development phases, we have done the following major changes to the 24-25 legacy project:

- Switch to Stripe Connect (Stripe -> Stripe Connect)
- Checkout and payment workflow redesign
- Coupon creation and application
- Donation feature
- Refactored transfer and payout logic
- Separate tikcet management and money management apart (Stripe -> Pretix + Stripe)
- Pretix ticketing system integration and stock management
- Pretix emailing and ticket scanning
- Registration workflow redesign (OR -> AND)
- Separate Order with Cart and make Order an immutable snapshot of Cart
- History order display for logged-in accounts
- Gig set-up page improvements
- Artists' statistics
- Search bar
- Some admin page polishing

Plus some of external configuration works (Stripe & Pretix & Deployment VM config)

## Desired Future Features

Here are some desired features you may wish to develop in the next year (but start with customer's most desired features first!)

- Whitelabeling
- Subscription (our structure natually supports this feature, but you need to consult how the customer wish to use this)
- Platform-level Coupon
- Integration tests to automate API related testings
- Email & password change functionality
- Detailed Order display pages (click on certain order and it shows more information)
- Refund functionality (will need to sync between Stripe and Pretix, with pending transfer design it will be easy to retrieve money that's not yet paid out)
- Checkout page billing details improvement (legislation requirements)
- Syncing from Pretix to also display the status of ordered tickets (redeemed etc.)
- Further admin page polishing (from what we know, the other group in our year that has been working for the customer has some very good admin page polishing stuff built by Django + React. You may try to integrate the projects together)
- Utilise Pretix more and make use of its fancy features
- Better & easier deployment
- Self-hosted Pretix (need some investigation into deployment, could avoid Pretix fee and do more personalised stuff)
- Testing & QA & ensure the behaviour is robust enough for production use
- Better syncing with Pretix
- Tutorials / instructions about detailed scan/check-in workflows for artists' use


As you can see, most of them involves product-level designing decisions and you should communicate with your customer very actively to understand what they want.

## Known limitations

During the development phase, we noticed some problems & bugs that you could try to improve:

- The checkout fee calculation thing is highly coupled and might be very hard to modify / add something
- Money calculation of checkout flow used decimals. There might be problems regarding the precision. Please give it further checks
- Currently the pending transfers are calculated with regard of Artist per cart, not Gigs. If an Order has a soon-happening gig and a very distant gig by an artist, the transfer won't be made until the distant one finishes. Better alternative might be binding pending transfer to individual OrderItems, not Artists.
- There's some minor use of cms, seems like last year has not agreed on how it's been used. They could probably just be removed
- The gig creation page's venue availability & auto-fill map API functionality are somehow not very easy to use
- Current logic assumes the Stripe fee is beared by the platform, which lead to problems (e.g. Stripe fee too high that platform cannot gain profit from 1.25 platform fee). You might need to ask the customer about how they wish to do this
- No Pretix side syncing of price after coupon application. Pretix always take away a portion of transaction fee based on the product price, not checkout price. Using self-hosted Pretix (which has no transaction fee) could resolve this. Or otherwise, set a maximum gig price to prevent platform from negative profit.
- The Client profile page and Artist profile page could be improved
- Artists should have all the functionalities clients has
- Some changes (especially regarding Artists) in admin page does not work
- The current population script will flood the Pretix Dashboard with dummy events. Which is hard to manage after few populations
- My_ticket page should be called My_order, we didn't change the naming as the page was altered from my_ticket. It's better to make it universal
- My order page's orderitems texts have horizontal align issues
