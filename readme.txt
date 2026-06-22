原则1：严格区分template与config的功能，template是添加属性，config是对已有属性进行初始化实例化。

原则2：WaterParcel在template设置的时候不知道具体有什么属性，等待config里填充，因此config不直接传递实例，而是传递所有必要生成实例的信息。在这种情况下，实例化后可以添加为属性，因为这是借助了post_init方法的转化，验证并且以规范安全的预定方式添加的属性，而不是config直接添加的，因此是允许的。【但即使是post_init添加的也是通过调用containerstate._create_state_instance添加的】

原则3：containerstate除了添加state作为属性外，还有一个重要功能就是协调属性间的运行和简单的信息传递，也就是bulletinboard功能，所以直接把添加的转化为属性也是必要的。

原则4【待开发】：目前出现了太多的需要设置的属性与默认的属性，需要管理config添加必要的和可选的，供其他用户使用

原则5：（1）在config里直接传入新的类信息实现嵌套，过于自由且冒着改变原属性类型的风险，不可控，需要取缔（因此注释了上面代码的第二条process_nested_config）；（2）有关在template里对一个属性设置嵌套类的功能，现在是可以这样设置的，是否是必需且常用的？尤其是在水资源系统整合模拟领域（推荐保留-template定义模式）（3）还有一种传入类的方法，相比于前两种来说是手动的，即目前WaterParcel的技术路线，传入一个dict来模仿template，然后通过定义post_init方法来处理这个dict从而动态生成嵌套类，这样更可控但同时也需要用户设置post_init，显得稍微有点麻烦，但是用户也可以通过设置post_init来扩展他想要实现的附属功能 （动态config定义模式）

原则6：ratio应该是arc的功能，设置对应的request方向/变量名/ratio，只要检测到就乘以，但需要检查功能（比如ratio相加等于1，否则警告）；
	     感觉不需要node_specific模式，因为tank1可以给tank2/3相同的信息（或者同时包含23的信息）让他们自己各取所需；
	     感觉可能需要node_order模式，即一个满了，再推另一个，实时feedback更改state再发送；
	     目前采取的还是先构建request-arc关联，然后直接推送，而不是每个时间步长都检查资格，为了省计算量 - 但是可能会牺牲动态灵活性（比如增加/更改arc）！！！需要重视 - 可以在model层面设计事件模式，在某个时间点，执行修改参数/修改node-arc连接等等/重新加载，重新运算等等。
	      iomanager不再一步到位生成generators，其lib仍然保存request信息，等在node里面连接完毕arcs之后再生成generators

原则7：一些情境：
设计阶段已知要加入的state（固定state）
设计阶段已知要加入的state类但不知道具体数量（动态state）- 因而需要type_defaults来批量设置同时允许个性化 - 传统使用init里面设定的，我现在想直接批量不走init

原则8：目前bulletinboard已经分为两种方式：注册keys自动发布+机动自行发布 【还未标准化管理！】
###########################
一些需要优化的功能设计：
