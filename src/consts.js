// Tables that travel inside the model. Characters beyond ASCII, then the accents: [combining mark, letters that take it]
const TYPO = [8216, 8217, 8220, 8221, 8222, 171, 187, 8211, 8212, 8230, 8226, 183, 176, 8364, 163, 165, 169, 174, 8482, 215, 177, 8594, 8592, 10003, 167, 189, 178, 179, 181, 191, 161, 230, 248, 339, 223, 240, 254, 322, 273, 305, 198, 216, 338, 208, 222, 321, 272],
  ACC = [[768, 'aeiou'], [769, 'aeiouyzcnslr'], [770, 'aeiou'], [771, 'ano'], [776, 'aeiouy'], [778, 'au'], [807, 'csgklnr'], [808, 'aeiu'], [780, 'cdenrstzl'], [774, 'ag'], [775, 'zegI'], [772, 'aeiou'], [779, 'ou'], [806, 't']];
module.exports = { typo: TYPO, acc: ACC };
