"""Offline civil dates, independent of the machine's UTC offset."""
import json
import sys
import holidays

def dates(region, language, year):
    if region not in holidays.list_supported_countries():
        region = {'pt_BR':'BR', 'es':'ES'}.get(language,'US')
    calendar = holidays.country_holidays(region, years=[year-1, year, year+1],
                                         language=language, observed=True)
    return {day.isoformat(): name for day,name in calendar.items()}

if __name__ == '__main__':
    print(json.dumps(dates(sys.argv[1],sys.argv[2],int(sys.argv[3]))))
