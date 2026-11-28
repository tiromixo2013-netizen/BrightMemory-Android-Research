#include "BMIRuntimeUMGInjectionProbe.h"

#include "Blueprint/UserWidget.h"
#include "Blueprint/WidgetTree.h"
#include "Components/ScrollBox.h"
#include "Components/TextBlock.h"
#include "Containers/Ticker.h"
#include "UObject/UObjectIterator.h"

namespace
{
    FDelegateHandle InjectionTickerHandle;

    bool TryInjectIntoGraphicsMenu(float)
    {
        for (TObjectIterator<UUserWidget> It; It; ++It)
        {
            UUserWidget* Menu = *It;
            if (!IsValid(Menu) || Menu->IsTemplate() ||
                Menu->GetClass()->GetName() != TEXT("BMI_Graphics_UMG_C") ||
                !Menu->GetWorld() || !Menu->WidgetTree)
            {
                continue;
            }

            // The marker name also makes this operation idempotent if the
            // ticker sees the same live menu on several consecutive frames.
            if (Menu->GetWidgetFromName(TEXT("BMI_RuntimeInjectionProbe")))
            {
                continue;
            }

            UScrollBox* GraphicsList = Cast<UScrollBox>(
                Menu->GetWidgetFromName(TEXT("ScrollBoxs")));
            if (!GraphicsList)
            {
                UE_LOG(LogTemp, Warning,
                    TEXT("BMI UMG probe: found graphics page but ScrollBoxs was not found."));
                continue;
            }

            UTextBlock* Marker = Menu->WidgetTree->ConstructWidget<UTextBlock>(
                UTextBlock::StaticClass(), TEXT("BMI_RuntimeInjectionProbe"));
            if (!Marker)
            {
                UE_LOG(LogTemp, Error, TEXT("BMI UMG probe: could not construct marker widget."));
                continue;
            }

            Marker->SetText(FText::FromString(
                TEXT("[TEST] Runtime UMG row injected into original graphics list")));
            Marker->SetColorAndOpacity(FSlateColor(FLinearColor(0.25f, 1.0f, 0.35f, 1.0f)));
            FSlateFontInfo Font = Marker->GetFont();
            Font.Size = 18;
            Marker->SetFont(Font);
            Marker->SetAutoWrapText(true);

            if (GraphicsList->AddChild(Marker))
            {
                UE_LOG(LogTemp, Display,
                    TEXT("BMI UMG probe PASS: appended a runtime TextBlock to BMI_Graphics_UMG_C::ScrollBoxs."));
            }
            else
            {
                UE_LOG(LogTemp, Error, TEXT("BMI UMG probe: ScrollBoxs rejected the marker child."));
                Marker->RemoveFromParent();
            }
        }
        return true;
    }
}

void StartBMIRuntimeUMGInjectionProbe()
{
    if (!InjectionTickerHandle.IsValid())
    {
        InjectionTickerHandle = FTicker::GetCoreTicker().AddTicker(
            FTickerDelegate::CreateStatic(&TryInjectIntoGraphicsMenu), 0.5f);
        UE_LOG(LogTemp, Log, TEXT("BMI UMG runtime injection probe started."));
    }
}

void StopBMIRuntimeUMGInjectionProbe()
{
    if (InjectionTickerHandle.IsValid())
    {
        FTicker::GetCoreTicker().RemoveTicker(InjectionTickerHandle);
        InjectionTickerHandle.Reset();
    }
}
