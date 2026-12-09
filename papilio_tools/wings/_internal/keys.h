#ifndef PAPILIO_WINGS_KEYS_H
#define PAPILIO_WINGS_KEYS_H

#include "wings.h"

bool wings_keys_valid(WingsKeys keys);
bool wings_keys_match(WingsKeys a, WingsKeys b);
bool wings_key_missing(WingsKeys keys, size_t row);
uint64_t wings_key_hash(WingsKeys keys, size_t row);
int wings_key_cmp(WingsKeys a, size_t i, WingsKeys b, size_t j, const WingsOrder *rules);

#endif
