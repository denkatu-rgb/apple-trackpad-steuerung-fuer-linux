#include <QCoreApplication>
#include <QPluginLoader>
#include <QJsonObject>
#include <QDebug>
#include <cstdio>
#include "effect/effect.h"
int main(int argc,char **argv)
{
    QCoreApplication app(argc,argv);
    if(argc!=2) return 1;
    QPluginLoader loader(QString::fromLocal8Bit(argv[1]));
    QObject *obj=loader.instance();
    if(!obj) {qCritical()<<loader.errorString();return 2;}
    auto *factory=qobject_cast<KWin::EffectPluginFactory *>(obj);
    if(!factory) {qCritical()<<"Not a KWin effect factory";return 3;}
    if(factory->enabledByDefault()) return 4;
    if(factory->isSupported()) return 5; // No initialized KWin here.
    std::puts("KWin effect factory loaded; disabled by default; refuses unsupported session");
    if(!loader.unload()) {qCritical()<<loader.errorString();return 6;}
    std::puts("Plugin unloaded successfully.");
    return 0;
}
