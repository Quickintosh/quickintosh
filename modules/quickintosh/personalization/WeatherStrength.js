.pragma library

// Visual weights, not precipitation measurements. WMO categories match WeatherState.
function rain(code, kind) {
    if(kind!=='rain' && kind!=='storm')return 0;
    const levels={51:.18,53:.26,55:.36,56:.18,57:.32,
                  61:.40,63:.60,65:.85,66:.40,67:.85,
                  80:.40,81:.65,82:1,95:.70,96:.85,99:1};
    return levels[code] ?? (kind==='storm' ? .70:.45);
}
