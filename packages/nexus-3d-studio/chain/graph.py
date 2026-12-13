"""Dependencies checked both during production and on independent read-back."""
def graph(field):
    stages={
        'plot':['estate'],
        'geometry':['estate'],
        'zones':['estate'],
        'layout':['estate','zones'],
        'light':['estate','geometry'],
        'semantic':['estate'],
        'terrain':['estate','geometry','semantic'],
        'exchange':['estate','geometry','semantic','zones','layout'],
        'bim':['exchange','zones','layout'],
        'catalog':['estate','exchange','bim','light','terrain','layout','semantic'],
        'routes':['catalog']}
    if field:
        stages.update(survey=['estate','plot'],fit=['survey'])
    stages.update(miniature=['estate','plot']+(['survey'] if field else []),
        inspect=['exchange','light','miniature']+(['fit','survey'] if field else []),
        walk=['estate','plot','exchange','routes','inspect']+(['survey','fit'] if field else []),
        web=['estate','inspect','miniature','walk','routes','semantic','geometry','light','catalog','exchange','zones','plot']
             +(['survey','fit'] if field else []),
        offline=['web','walk','routes'],performance=['web'],
        contract=['offline','performance','inspect','miniature','walk','bim','exchange','geometry','terrain','catalog','light',
                  'semantic','routes','layout','zones','plot']+(['survey','fit'] if field else []),
        delivery=['contract','web'])
    return stages
