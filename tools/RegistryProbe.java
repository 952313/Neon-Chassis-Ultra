import dev.neonchassis.NeonRegistries;
import net.minecraft.Bootstrap;
import net.minecraft.SharedConstants;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;

public class RegistryProbe {
    public static void main(String[] args) {
        SharedConstants.createGameVersion();
        Bootstrap.initialize();
        NeonRegistries.register();
        var generic = Registries.ITEM.get(NeonRegistries.id("pc_case"));
        System.out.println("generic=" + System.identityHashCode(generic) + " " + generic.getClass());
        NeonRegistries.CASES.forEach((name, item) -> {
            var stack = new ItemStack(item);
            System.out.println(name + " item=" + System.identityHashCode(item) + " class=" + item.getClass()
                    + " sameAsGeneric=" + (item == generic) + " stackItem=" + System.identityHashCode(stack.getItem())
                    + " stackSameAsGeneric=" + (stack.getItem() == generic)
                    + " id=" + Registries.ITEM.getId(stack.getItem()) + " name=" + stack.getName().getString());
        });
        System.out.println("PARTS=" + NeonRegistries.PARTS.size() + " CASES=" + NeonRegistries.CASES.size());
        for (var item : NeonRegistries.PARTS.values()) {
            if (item == generic || new ItemStack(item).getItem() == generic) {
                System.out.println("PARTS COLLISION: " + Registries.ITEM.getId(item));
            }
        }
    }
}
