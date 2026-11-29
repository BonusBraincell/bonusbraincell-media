# X thread · BB-20261129-017 · Why aren't credit card numbers random?

1/ Your card number looks random. It isn't. A checkout page can spot one wrong digit before it asks any bank. Here's how. 🧵

2/ The first digits identify who issued the card. Visa cards, for example, start with a 4.

3/ The middle digits identify the account. The last digit is different: it's a check digit, calculated from all the others.

4/ The math (the Luhn check): starting from the right, double every second digit. If a result has two digits, add them (14 becomes 1 + 4 = 5).

5/ Add everything up. For a valid number, the total ends in zero. Our made-up example, 5281373, totals 30. Change the 8 to a 9 and it totals 31: rejected.

6/ It catches any single mistyped digit and almost every swap of neighbouring digits. The one swap it misses: 09 and 90.

7/ IBM scientist Hans Peter Luhn patented the method in 1960. It catches typos, not thieves: anyone can do the math.

8/ Full 50-second animated version on our channels. Follow @bonusbraincell for one bonus braincell per scroll.
