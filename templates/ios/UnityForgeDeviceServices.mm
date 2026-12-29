// Copy to Assets/Plugins/iOS. Intended for iOS 15 or newer.
#import <GameController/GameController.h>
#import <UIKit/UIKit.h>

extern "C" int UFReadController(float *axes, uint32_t *buttons)
{
    if (!axes || !buttons) return 0;
    for (int i = 0; i < 8; ++i) axes[i] = 0;
    *buttons = 0;
    GCExtendedGamepad *pad = nil;
    for (GCController *controller in GCController.controllers) {
        if (controller.extendedGamepad) { pad = controller.extendedGamepad; break; }
    }
    if (!pad) return 0;
    axes[0] = pad.leftThumbstick.xAxis.value;
    axes[1] = pad.leftThumbstick.yAxis.value;
    axes[2] = pad.rightThumbstick.xAxis.value;
    axes[3] = pad.rightThumbstick.yAxis.value;
    axes[4] = pad.dpad.xAxis.value;
    axes[5] = pad.dpad.yAxis.value;
    axes[6] = pad.leftTrigger.value;
    axes[7] = pad.rightTrigger.value;
    GCControllerButtonInput *inputs[] = {
        pad.buttonA, pad.buttonB, pad.buttonX, pad.buttonY,
        pad.leftShoulder, pad.rightShoulder, pad.leftTrigger, pad.rightTrigger,
        pad.buttonMenu, pad.buttonOptions
    };
    for (unsigned int i = 0; i < sizeof(inputs) / sizeof(inputs[0]); ++i) {
        if (inputs[i].pressed) *buttons |= (1u << i);
    }
    return 1;
}

extern "C" void UFImpact(float intensity)
{
    if (!NSThread.isMainThread || UIApplication.sharedApplication.applicationState != UIApplicationStateActive ||
        !(intensity > 0.0f)) return;
    static UIImpactFeedbackGenerator *generator;
    if (!generator) generator = [[UIImpactFeedbackGenerator alloc] initWithStyle:UIImpactFeedbackStyleMedium];
    [generator impactOccurredWithIntensity:MIN(1.0f, intensity)];
    [generator prepare];
}
