# Redrawn tiles (demo): only the turf edge of GRASS.  The soil below it keeps the original speckle.
def apply(MT):
    rows, pal, solid = MT['GRASS']
    turf = ['1111111111111111'] + ['3333333333333333'] * 4 + ['1333333113333331', '2133331221333312', '2211112222111122']
    MT['GRASS'] = (turf + list(rows[8:]), pal, solid)
