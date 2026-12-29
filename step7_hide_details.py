"""Step 7: see what is hidden before a trace is saved or sent."""
import sys

from helpdesk.tracing import hide

text = " ".join(sys.argv[1:]) or "My card 4111 1111 1111 1111 was blocked. Mail me at asha@example.com or call 98765 43210"
print("CUSTOMER TYPED:", text)
print("TRACE STORES:  ", hide(text))
