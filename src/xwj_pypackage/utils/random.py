import random
def get_zone(max_len,zone_len,is_random=False,start=0,verbose=False):
    if is_random:
        start=random.randint(0,max_len-1)
    else:
        start=start
    end=start+zone_len
    zone=[start,end]
    if verbose:
        print(f'is_random:{is_random},start:{start},end:{end}')
    return zone