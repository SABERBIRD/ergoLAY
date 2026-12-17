"""Choose one continuous AltGr hold per block of required and transparent keys."""
def hold(word, required, transparent):
    held = [c in required for c in word]
    if transparent and any(held):
        for i in range(1,len(word)):
            if word[i] in transparent and held[i-1]:
                held[i] = True
        for i in range(len(word)-2,-1,-1):
            if word[i] in transparent and held[i+1]:
                held[i] = True
    return held
