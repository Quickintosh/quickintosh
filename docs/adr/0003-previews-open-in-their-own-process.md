# Previews open in their own process

Quick Look opens files nobody has checked: pictures that unpack to gigabytes, drawings with endless filters, damaged documents. A thread cannot be stopped from outside and shares its memory with everything else, so one such file held up all later previews or the desktop itself. Each preview is therefore made in a separate process that is told about newer requests and killed, with everything it started, when it does not react. It stays between previews because starting Python and its libraries takes about a tenth of a second, and it leaves when Quick Look has been closed for a while.

## Considered Options

Threads in the worker: no way to stop a decoder that is busy, and memory it took is not reliably returned.

One process for each file: cleaner, but every arrow key would pay for the start.
